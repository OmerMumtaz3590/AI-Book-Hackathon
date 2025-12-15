"""
End-to-end VLA pipeline for the Vision-Language-Action system.

This module orchestrates the complete VLA workflow from voice command to robot action execution.
"""
import asyncio
from typing import Dict, Any, Optional, List
import time
from datetime import datetime

from ..models.voice_command import VoiceCommand, VoiceCommandStatus
from ..models.cognitive_plan import CognitivePlan, CognitivePlanStatus
from ..models.ros2_action import ROS2Action, ROS2ActionStatus
from ..models.humanoid_robot import HumanoidRobot, HumanoidRobotStatus

from ..services.whisper_service import WhisperService
from ..services.cognitive_planning import CognitivePlanningService
from ..ros2.action_sequencer import ActionSequencer, ExecutionResult
from ..ros2.robot_interface import RobotInterface

from ..utils.logging import get_logger
from ..utils.errors import VLAError, VoiceProcessingError, PlanningError, ExecutionError, RobotConnectionError
from ..config import VLAConfig


class VLAPipeline:
    """
    End-to-end Vision-Language-Action pipeline orchestrator.

    This class manages the complete workflow from voice input to robot action execution.
    """

    def __init__(self, robot_name: str = "default_humanoid", robot_namespace: str = "/robot"):
        self.config = VLAConfig()
        self.logger = get_logger("VLAPipeline")

        # Initialize services
        self.whisper_service = WhisperService()
        self.planning_service = CognitivePlanningService()
        self.action_sequencer = ActionSequencer(robot_namespace=robot_namespace)
        self.robot_interface = RobotInterface(robot_name=robot_name, namespace=robot_namespace)

        # Pipeline state
        self.is_initialized = False
        self.pipeline_status = "idle"
        self.last_execution_time = None

    async def initialize(self) -> bool:
        """
        Initialize the VLA pipeline and connect to required services.

        Returns:
            True if initialization successful, False otherwise
        """
        try:
            self.logger.info("Initializing VLA pipeline")

            # Validate configuration
            if not self.config.validate_config():
                self.logger.error("Configuration validation failed")
                return False

            # Check API key availability before proceeding
            if not self.config.OPENAI_API_KEY:
                self.logger.error("OpenAI API key not configured")
                return False

            # Connect to robot
            robot_connected = await self.robot_interface.connect()
            if not robot_connected:
                self.logger.error("Failed to connect to robot")
                return False

            # Verify services are available by performing quick checks
            try:
                # Test Whisper service by making a simple API call (if we have a test audio)
                await self.whisper_service.validate_config()
            except Exception as e:
                self.logger.warning(f"Whisper service validation issue: {str(e)}")

            try:
                # Test robot interface
                robot_status = await self.robot_interface.get_robot_status()
                self.logger.info(f"Robot connected: {robot_status.name}, status: {robot_status.status}")
            except Exception as e:
                self.logger.error(f"Robot interface test failed: {str(e)}")
                return False

            # Verify services are available
            self.is_initialized = True
            self.pipeline_status = "ready"

            self.logger.info("VLA pipeline initialized successfully")
            return True

        except Exception as e:
            self.logger.error(f"Error initializing VLA pipeline: {str(e)}")
            self.is_initialized = False
            self.pipeline_status = "error"
            return False

    async def process_voice_command(self, audio_file_path: str, language: Optional[str] = None) -> VoiceCommand:
        """
        Process a voice command through the complete VLA pipeline.

        Args:
            audio_file_path: Path to the audio file containing the voice command
            language: Optional language code for Whisper processing

        Returns:
            VoiceCommand object with the processed command
        """
        if not self.is_initialized:
            raise VLAError("VLA pipeline is not initialized")

        start_time = time.time()
        self.pipeline_status = "processing_voice"

        try:
            self.logger.info(f"Processing voice command from: {audio_file_path}")

            # Step 1: Process audio with Whisper
            self.logger.debug("Step 1: Processing audio with Whisper")
            voice_command = await self.whisper_service.process_audio_file(audio_file_path, language)

            if voice_command.status == VoiceCommandStatus.FAILED:
                raise VoiceProcessingError(f"Voice processing failed: {voice_command.error_message}")

            # Validate transcription quality
            is_quality_valid = await self.whisper_service.validate_transcription_quality(voice_command)
            if not is_quality_valid:
                self.logger.warning(f"Transcription quality below threshold: {voice_command.confidence}")

            self.logger.info(f"Voice command processed: {voice_command.transcription}")
            self.logger.debug(f"Voice processing completed in {time.time() - start_time:.2f}s")

            return voice_command

        except Exception as e:
            self.logger.error(f"Error in voice processing: {str(e)}")
            self.pipeline_status = "error"
            raise

    async def generate_cognitive_plan(self, voice_command: VoiceCommand,
                                    robot_capabilities: Optional[List[str]] = None) -> CognitivePlan:
        """
        Generate a cognitive plan from a voice command.

        Args:
            voice_command: The voice command to generate a plan for
            robot_capabilities: List of robot capabilities to consider (optional)

        Returns:
            CognitivePlan object with the generated plan
        """
        if not self.is_initialized:
            raise VLAError("VLA pipeline is not initialized")

        start_time = time.time()
        self.pipeline_status = "generating_plan"

        try:
            self.logger.info(f"Generating cognitive plan for command: {voice_command.transcription}")

            # Step 2: Generate cognitive plan with LLM
            self.logger.debug("Step 2: Generating cognitive plan with LLM")
            cognitive_plan = await self.planning_service.generate_plan(voice_command, robot_capabilities)

            if cognitive_plan.status == CognitivePlanStatus.REJECTED:
                raise PlanningError(f"Plan generation failed: {cognitive_plan.execution_log}")

            # Validate the generated plan
            validation_result = await self.planning_service.validate_plan(cognitive_plan)
            if not validation_result['is_valid']:
                self.logger.warning(f"Plan validation issues: {validation_result['issues']}")

            # Safety validation: check for potentially unsafe action sequences
            safety_result = await self._validate_action_safety(cognitive_plan.action_sequence)
            if not safety_result['is_safe']:
                self.logger.warning(f"Plan safety issues: {safety_result['safety_issues']}")

            self.logger.info(f"Cognitive plan generated with {len(cognitive_plan.action_sequence)} actions")
            self.logger.debug(f"Plan generation completed in {time.time() - start_time:.2f}s")

            return cognitive_plan

        except Exception as e:
            self.logger.error(f"Error in cognitive planning: {str(e)}")
            self.pipeline_status = "error"
            raise

    async def execute_plan_on_robot(self, cognitive_plan: CognitivePlan) -> ExecutionResult:
        """
        Execute a cognitive plan on the robot.

        Args:
            cognitive_plan: The cognitive plan to execute

        Returns:
            ExecutionResult object with execution details
        """
        if not self.is_initialized:
            raise VLAError("VLA pipeline is not initialized")

        # Safety check: validate the plan before execution
        validation_result = await self.planning_service.validate_plan(cognitive_plan)
        if not validation_result['is_valid']:
            raise PlanningError(f"Plan validation failed: {validation_result['issues']}")

        # Safety check: ensure robot is in safe state
        robot_status = await self.robot_interface.get_robot_status()
        if robot_status.status.value not in ["idle", "ready"]:
            raise RobotConnectionError(f"Robot is not in safe state for execution: {robot_status.status.value}")

        start_time = time.time()
        self.pipeline_status = "executing_plan"

        try:
            self.logger.info(f"Executing cognitive plan with {len(cognitive_plan.action_sequence)} actions")

            # Step 3: Execute the plan on the robot
            self.logger.debug("Step 3: Executing plan on robot")
            execution_result = await self.action_sequencer.execute_plan(cognitive_plan)

            self.logger.info(f"Plan execution completed. Success: {execution_result.success}")
            self.logger.debug(f"Plan execution completed in {time.time() - start_time:.2f}s")

            return execution_result

        except Exception as e:
            self.logger.error(f"Error in plan execution: {str(e)}")
            self.pipeline_status = "error"

            # Emergency stop if execution fails during action
            try:
                await self.robot_interface.emergency_stop()
                self.logger.info("Emergency stop issued due to execution error")
            except Exception as stop_error:
                self.logger.error(f"Emergency stop also failed: {str(stop_error)}")

            raise

    async def execute_end_to_end(self, audio_file_path: str, language: Optional[str] = None,
                               robot_capabilities: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Execute the complete end-to-end VLA pipeline.

        Args:
            audio_file_path: Path to the audio file containing the voice command
            language: Optional language code for Whisper processing
            robot_capabilities: List of robot capabilities to consider (optional)

        Returns:
            Dictionary with complete execution results
        """
        if not self.is_initialized:
            raise VLAError("VLA pipeline is not initialized")

        # Safety check: verify robot connection and status
        try:
            robot_status = await self.robot_interface.get_robot_status()
            if robot_status.status.value not in ["idle", "ready"]:
                raise RobotConnectionError(f"Robot is not in safe state for execution: {robot_status.status.value}")
        except Exception as e:
            raise RobotConnectionError(f"Cannot verify robot safety status: {str(e)}")

        start_time = time.time()
        execution_log = []
        error_occurred = False
        error_message = None

        try:
            self.logger.info(f"Starting end-to-end VLA execution for: {audio_file_path}")
            execution_log.append(f"Started at {datetime.now().isoformat()}")

            # Safety check: validate audio file exists
            import os
            if not os.path.exists(audio_file_path):
                raise FileNotFoundError(f"Audio file does not exist: {audio_file_path}")

            # Step 1: Process voice command
            self.logger.debug("Executing Step 1: Voice processing")
            voice_command = await self.process_voice_command(audio_file_path, language)
            execution_log.append(f"Voice processing completed: {voice_command.transcription}")

            # Safety check: verify transcription quality
            if voice_command.confidence < self.config.WHISPER_TRANSCRIPTION_THRESHOLD:
                self.logger.warning(f"Low transcription confidence: {voice_command.confidence}, threshold: {self.config.WHISPER_TRANSCRIPTION_THRESHOLD}")

            # Step 2: Generate cognitive plan
            self.logger.debug("Executing Step 2: Cognitive planning")
            cognitive_plan = await self.generate_cognitive_plan(voice_command, robot_capabilities)
            execution_log.append(f"Plan generation completed with {len(cognitive_plan.action_sequence)} actions")

            # Step 3: Execute plan on robot
            self.logger.debug("Executing Step 3: Plan execution")
            execution_result = await self.execute_plan_on_robot(cognitive_plan)
            execution_log.append(f"Plan execution completed. Success: {execution_result.success}")

            # Final result
            total_time = time.time() - start_time
            result = {
                "success": execution_result.success and voice_command.status == VoiceCommandStatus.PROCESSED,
                "voice_command": voice_command.to_dict(),
                "cognitive_plan": cognitive_plan.to_dict(),
                "execution_result": {
                    "success": execution_result.success,
                    "completed_actions": execution_result.completed_actions,
                    "total_actions": execution_result.total_actions,
                    "execution_log": execution_result.execution_log,
                },
                "total_time": total_time,
                "timestamp": datetime.now().isoformat(),
                "execution_log": execution_log
            }

            self.logger.info(f"End-to-end execution completed. Success: {result['success']}, Time: {total_time:.2f}s")
            self.last_execution_time = datetime.now()
            self.pipeline_status = "completed"

            return result

        except Exception as e:
            error_occurred = True
            error_message = str(e)
            self.logger.error(f"End-to-end execution failed: {str(e)}")

            # Safety measure: issue emergency stop if error occurs during execution
            try:
                await self.robot_interface.emergency_stop()
                self.logger.info("Emergency stop issued due to execution error")
            except Exception as stop_error:
                self.logger.error(f"Emergency stop also failed: {str(stop_error)}")

            total_time = time.time() - start_time
            result = {
                "success": False,
                "error_message": error_message,
                "total_time": total_time,
                "timestamp": datetime.now().isoformat(),
                "execution_log": execution_log + [f"Error occurred: {error_message}"]
            }

            self.pipeline_status = "error"
            return result

    async def execute_command_text(self, command_text: str,
                                 robot_capabilities: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Execute a command provided as text (bypassing voice processing).

        Args:
            command_text: Natural language command as text
            robot_capabilities: List of robot capabilities to consider (optional)

        Returns:
            Dictionary with execution results
        """
        if not self.is_initialized:
            raise VLAError("VLA pipeline is not initialized")

        start_time = time.time()
        execution_log = []
        error_occurred = False
        error_message = None

        try:
            self.logger.info(f"Executing text command: {command_text}")
            execution_log.append(f"Started at {datetime.now().isoformat()}")

            # Create a mock voice command from the text
            from ..models.voice_command import VoiceCommandStatus
            voice_command = VoiceCommand(
                id="",
                audio_data_path="",
                transcription=command_text,
                confidence=1.0,  # Perfect confidence for text input
                status=VoiceCommandStatus.PROCESSED
            )
            execution_log.append(f"Text command prepared: {command_text}")

            # Generate cognitive plan
            cognitive_plan = await self.generate_cognitive_plan(voice_command, robot_capabilities)
            execution_log.append(f"Plan generation completed with {len(cognitive_plan.action_sequence)} actions")

            # Execute plan on robot
            execution_result = await self.execute_plan_on_robot(cognitive_plan)
            execution_log.append(f"Plan execution completed. Success: {execution_result.success}")

            # Final result
            total_time = time.time() - start_time
            result = {
                "success": execution_result.success,
                "voice_command": voice_command.to_dict(),
                "cognitive_plan": cognitive_plan.to_dict(),
                "execution_result": {
                    "success": execution_result.success,
                    "completed_actions": execution_result.completed_actions,
                    "total_actions": execution_result.total_actions,
                    "execution_log": execution_result.execution_log,
                },
                "total_time": total_time,
                "timestamp": datetime.now().isoformat(),
                "execution_log": execution_log
            }

            self.logger.info(f"Text command execution completed. Success: {result['success']}, Time: {total_time:.2f}s")
            self.last_execution_time = datetime.now()
            self.pipeline_status = "completed"

            return result

        except Exception as e:
            error_occurred = True
            error_message = str(e)
            self.logger.error(f"Text command execution failed: {str(e)}")

            total_time = time.time() - start_time
            result = {
                "success": False,
                "error_message": error_message,
                "total_time": total_time,
                "timestamp": datetime.now().isoformat(),
                "execution_log": execution_log + [f"Error occurred: {error_message}"]
            }

            self.pipeline_status = "error"
            return result

    async def get_pipeline_status(self) -> Dict[str, Any]:
        """
        Get the current status of the VLA pipeline.

        Returns:
            Dictionary with pipeline status information
        """
        robot_status = await self.robot_interface.get_robot_status() if self.is_initialized else None

        status = {
            "pipeline_status": self.pipeline_status,
            "is_initialized": self.is_initialized,
            "last_execution_time": self.last_execution_time.isoformat() if self.last_execution_time else None,
            "robot_status": robot_status.to_dict() if robot_status else None,
            "timestamp": datetime.now().isoformat()
        }

        return status

    async def shutdown(self) -> bool:
        """
        Shutdown the VLA pipeline and disconnect from services.

        Returns:
            True if shutdown successful, False otherwise
        """
        try:
            self.logger.info("Shutting down VLA pipeline")

            # Disconnect from robot
            if self.is_initialized:
                await self.robot_interface.disconnect()

            self.is_initialized = False
            self.pipeline_status = "shutdown"

            self.logger.info("VLA pipeline shutdown completed")
            return True

        except Exception as e:
            self.logger.error(f"Error shutting down VLA pipeline: {str(e)}")
            return False

    async def calibrate_pipeline(self) -> bool:
        """
        Calibrate the VLA pipeline for optimal performance.

        Returns:
            True if calibration successful, False otherwise
        """
        try:
            self.logger.info("Calibrating VLA pipeline")

            # Calibrate robot sensors
            calibration_success = await self.robot_interface.calibrate_sensors()
            if not calibration_success:
                self.logger.warning("Robot calibration failed, continuing with existing calibration")

            # Verify all services are responsive
            # (In a real implementation, this would test each service)

            self.logger.info("VLA pipeline calibration completed")
            return True

        except Exception as e:
            self.logger.error(f"Error calibrating VLA pipeline: {str(e)}")
            return False

    async def get_system_health(self) -> Dict[str, Any]:
        """
        Get the health status of the entire VLA system.

        Returns:
            Dictionary with system health information
        """
        try:
            health_status = {
                "timestamp": datetime.now().isoformat(),
                "pipeline_status": self.pipeline_status,
                "services": {
                    "whisper": {"status": "available" if self.config.OPENAI_API_KEY else "unavailable"},
                    "planning": {"status": "available" if self.config.OPENAI_API_KEY else "unavailable"},
                    "action_sequencer": {"status": "available"},
                    "robot_interface": {"status": "available" if self.is_initialized else "unavailable"}
                }
            }

            # Get robot health if available
            if self.is_initialized:
                try:
                    telemetry = await self.robot_interface.get_robot_telemetry()
                    health_status["robot_telemetry"] = telemetry
                except Exception:
                    health_status["robot_telemetry"] = {"status": "error", "message": "Could not retrieve telemetry"}

            return health_status

        except Exception as e:
            self.logger.error(f"Error getting system health: {str(e)}")
            return {
                "timestamp": datetime.now().isoformat(),
                "status": "error",
                "message": str(e)
            }

    async def _validate_action_safety(self, action_sequence: List[ROS2Action]) -> Dict[str, Any]:
        """
        Validate an action sequence for safety issues.

        Args:
            action_sequence: List of actions to validate

        Returns:
            Dictionary with safety validation results
        """
        safety_result = {
            'is_safe': True,
            'safety_issues': [],
            'safety_recommendations': []
        }

        try:
            # Check for potentially unsafe action patterns
            for i, action in enumerate(action_sequence):
                # Check for excessive timeouts
                if action.timeout > 60:  # More than 1 minute
                    safety_result['safety_issues'].append(f"Action {i} has excessive timeout: {action.timeout}s")
                    safety_result['safety_recommendations'].append(f"Reduce timeout for action {action.action_type} to under 60 seconds")

                # Check for unsafe movement patterns
                if action.action_type == 'move_to':
                    params = action.parameters
                    if 'target_location' in params:
                        target = params['target_location'].lower()
                        # Check for potentially unsafe locations
                        unsafe_locations = ['cliff', 'edge', 'danger', 'hazard']
                        if any(unsafe in target for unsafe in unsafe_locations):
                            safety_result['safety_issues'].append(f"Action {i} moves to potentially unsafe location: {target}")
                            safety_result['safety_recommendations'].append("Verify target location safety before execution")

                # Check for repeated actions that might indicate a loop
                if i > 0 and action.action_type == action_sequence[i-1].action_type:
                    # Check if it's the same specific action (not just type)
                    if action.parameters == action_sequence[i-1].parameters:
                        safety_result['safety_issues'].append(f"Action {i} appears to be a duplicate of previous action")
                        safety_result['safety_recommendations'].append("Consider if repeated action is necessary")

            # Overall sequence safety checks
            if len(action_sequence) > 100:  # Too many actions in sequence
                safety_result['safety_issues'].append(f"Action sequence has too many actions: {len(action_sequence)}")
                safety_result['safety_recommendations'].append("Break down complex tasks into smaller plans")

            # Check if safety issues were found
            if safety_result['safety_issues']:
                safety_result['is_safe'] = False

        except Exception as e:
            self.logger.error(f"Error in safety validation: {str(e)}")
            safety_result['is_safe'] = False
            safety_result['safety_issues'].append(f"Safety validation error: {str(e)}")

        return safety_result


# Global VLA pipeline instance
vla_pipeline = VLAPipeline()