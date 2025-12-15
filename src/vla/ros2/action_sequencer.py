"""
ROS 2 action sequencer for VLA system.

This module handles the execution of action sequences on humanoid robots via ROS 2.
"""
import asyncio
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import QoSProfile
from rclpy.callback_groups import ReentrantCallbackGroup
from action_msgs.msg import GoalStatus

from ..models.ros2_action import ROS2Action, ROS2ActionStatus
from ..models.cognitive_plan import CognitivePlan, CognitivePlanStatus
from ..utils.logging import get_logger
from ..utils.errors import ExecutionError, RobotConnectionError
from ..config import VLAConfig


class ActionSequencerStatus(Enum):
    """Status of the action sequencer."""
    IDLE = "idle"
    EXECUTING = "executing"
    PAUSED = "paused"
    ERROR = "error"
    COMPLETED = "completed"


@dataclass
class ExecutionResult:
    """Result of action sequence execution."""
    success: bool
    completed_actions: int
    total_actions: int
    execution_log: str
    error_message: Optional[str] = None


class ActionSequencer:
    """Manages the execution of ROS 2 action sequences on humanoid robots."""

    def __init__(self, robot_namespace: str = "/humanoid_robot"):
        self.config = VLAConfig()
        self.logger = get_logger("ActionSequencer")
        self.robot_namespace = robot_namespace
        self.status = ActionSequencerStatus.IDLE
        self.current_plan_id = None
        self.current_action_index = 0

        # Initialize ROS 2 context if not already done
        from .ros2_node import initialize_ros2
        initialize_ros2()

    async def execute_plan(self, cognitive_plan: CognitivePlan) -> ExecutionResult:
        """
        Execute a cognitive plan on the robot.

        Args:
            cognitive_plan: The cognitive plan to execute

        Returns:
            Execution result with success status and details
        """
        try:
            self.logger.info(f"Starting execution of plan {cognitive_plan.id} with {len(cognitive_plan.action_sequence)} actions")
            self.status = ActionSequencerStatus.EXECUTING
            self.current_plan_id = cognitive_plan.id
            self.current_action_index = 0

            # Update plan status to executing
            cognitive_plan.status = CognitivePlanStatus.EXECUTED  # This will be updated as execution progresses

            execution_log = []
            error_occurred = False
            error_message = None

            # Sort actions by execution order
            sorted_actions = sorted(cognitive_plan.action_sequence, key=lambda x: x.execution_order)

            for i, action in enumerate(sorted_actions):
                self.current_action_index = i
                self.logger.debug(f"Executing action {i+1}/{len(sorted_actions)}: {action.action_type}")

                try:
                    # Update action status to executing
                    action.status = ROS2ActionStatus.EXECUTING
                    execution_log.append(f"Starting action {action.action_type}")

                    # Execute the action
                    success = await self._execute_single_action(action)

                    if success:
                        action.status = ROS2ActionStatus.COMPLETED
                        execution_log.append(f"Completed action {action.action_type}")
                        self.logger.debug(f"Successfully completed action {action.action_type}")
                    else:
                        action.status = ROS2ActionStatus.FAILED
                        error_occurred = True
                        error_message = f"Action {action.action_type} failed"
                        execution_log.append(f"Failed action {action.action_type}: {error_message}")
                        self.logger.error(f"Action {action.action_type} failed")
                        break  # Stop execution on failure

                    # Check for timeout
                    start_time = time.time()
                    while time.time() - start_time < action.timeout:
                        await asyncio.sleep(0.1)  # Check periodically

                except Exception as e:
                    action.status = ROS2ActionStatus.FAILED
                    error_occurred = True
                    error_message = f"Action {action.action_type} error: {str(e)}"
                    execution_log.append(error_message)
                    self.logger.error(f"Error executing action {action.action_type}: {str(e)}")
                    break

            # Update plan status based on execution results
            if error_occurred:
                cognitive_plan.status = CognitivePlanStatus.FAILED
            else:
                cognitive_plan.status = CognitivePlanStatus.EXECUTED

            result = ExecutionResult(
                success=not error_occurred,
                completed_actions=len([a for a in cognitive_plan.action_sequence if a.status == ROS2ActionStatus.COMPLETED]),
                total_actions=len(cognitive_plan.action_sequence),
                execution_log="; ".join(execution_log),
                error_message=error_message
            )

            self.status = ActionSequencerStatus.COMPLETED if not error_occurred else ActionSequencerStatus.ERROR
            self.logger.info(f"Plan execution completed. Success: {result.success}, Actions: {result.completed_actions}/{result.total_actions}")

            return result

        except Exception as e:
            self.logger.error(f"Error in plan execution: {str(e)}")
            self.status = ActionSequencerStatus.ERROR
            return ExecutionResult(
                success=False,
                completed_actions=0,
                total_actions=len(cognitive_plan.action_sequence),
                execution_log=f"Plan execution failed: {str(e)}",
                error_message=str(e)
            )

    async def _execute_single_action(self, action: ROS2Action) -> bool:
        """
        Execute a single ROS 2 action.

        Args:
            action: The action to execute

        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.debug(f"Executing action: {action.action_type} with params: {action.parameters}")

            # Map action type to execution method
            action_handlers = {
                'move_to': self._handle_move_to,
                'detect_object': self._handle_detect_object,
                'grasp_object': self._handle_grasp_object,
                'manipulate_object': self._handle_manipulate_object,
                'release_object': self._handle_release_object,
                'rotate': self._handle_rotate,
                'speak': self._handle_speak,
                'stop': self._handle_stop,
                'wait': self._handle_wait,
            }

            handler = action_handlers.get(action.action_type)
            if handler:
                success = await handler(action.parameters)
                return success
            else:
                self.logger.error(f"Unknown action type: {action.action_type}")
                return False

        except Exception as e:
            self.logger.error(f"Error executing action {action.action_type}: {str(e)}")
            return False

    async def _handle_move_to(self, parameters: Dict[str, Any]) -> bool:
        """
        Handle move_to action.

        Args:
            parameters: Action parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            target_location = parameters.get('target_location', 'unknown')
            approach_angle = parameters.get('approach_angle', 0)

            self.logger.info(f"Moving to location: {target_location}, approach angle: {approach_angle}")

            # In a real implementation, this would call ROS 2 navigation services
            # For simulation, we'll just wait and return success
            await asyncio.sleep(2)  # Simulate movement time

            return True
        except Exception as e:
            self.logger.error(f"Error in move_to action: {str(e)}")
            return False

    async def _handle_detect_object(self, parameters: Dict[str, Any]) -> bool:
        """
        Handle detect_object action.

        Args:
            parameters: Action parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            object_type = parameters.get('object_type', 'unknown')
            color = parameters.get('color')
            shape = parameters.get('shape')

            self.logger.info(f"Detecting object: type={object_type}, color={color}, shape={shape}")

            # In a real implementation, this would call ROS 2 perception services
            # For simulation, we'll just wait and return success
            await asyncio.sleep(1)  # Simulate detection time

            return True
        except Exception as e:
            self.logger.error(f"Error in detect_object action: {str(e)}")
            return False

    async def _handle_grasp_object(self, parameters: Dict[str, Any]) -> bool:
        """
        Handle grasp_object action.

        Args:
            parameters: Action parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            object_id = parameters.get('object_id', 'unknown')
            grasp_type = parameters.get('grasp_type', 'pinch')

            self.logger.info(f"Grasping object: {object_id}, grasp type: {grasp_type}")

            # In a real implementation, this would call ROS 2 manipulation services
            # For simulation, we'll just wait and return success
            await asyncio.sleep(1.5)  # Simulate grasping time

            return True
        except Exception as e:
            self.logger.error(f"Error in grasp_object action: {str(e)}")
            return False

    async def _handle_manipulate_object(self, parameters: Dict[str, Any]) -> bool:
        """
        Handle manipulate_object action.

        Args:
            parameters: Action parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            action = parameters.get('action', 'unknown')
            object_id = parameters.get('object_id', 'unknown')

            self.logger.info(f"Manipulating object: {object_id}, action: {action}")

            # In a real implementation, this would call ROS 2 manipulation services
            # For simulation, we'll just wait and return success
            await asyncio.sleep(2)  # Simulate manipulation time

            return True
        except Exception as e:
            self.logger.error(f"Error in manipulate_object action: {str(e)}")
            return False

    async def _handle_release_object(self, parameters: Dict[str, Any]) -> bool:
        """
        Handle release_object action.

        Args:
            parameters: Action parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            object_id = parameters.get('object_id', 'unknown')

            self.logger.info(f"Releasing object: {object_id}")

            # In a real implementation, this would call ROS 2 manipulation services
            # For simulation, we'll just wait and return success
            await asyncio.sleep(1)  # Simulate release time

            return True
        except Exception as e:
            self.logger.error(f"Error in release_object action: {str(e)}")
            return False

    async def _handle_rotate(self, parameters: Dict[str, Any]) -> bool:
        """
        Handle rotate action.

        Args:
            parameters: Action parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            angle = parameters.get('angle')
            direction = parameters.get('direction')

            if angle is not None:
                self.logger.info(f"Rotating by angle: {angle} degrees")
            elif direction:
                self.logger.info(f"Rotating in direction: {direction}")
            else:
                self.logger.warning("Rotate action has no angle or direction specified")
                return True  # Consider as successful but with warning

            # In a real implementation, this would call ROS 2 base rotation services
            # For simulation, we'll just wait and return success
            await asyncio.sleep(1)  # Simulate rotation time

            return True
        except Exception as e:
            self.logger.error(f"Error in rotate action: {str(e)}")
            return False

    async def _handle_speak(self, parameters: Dict[str, Any]) -> bool:
        """
        Handle speak action.

        Args:
            parameters: Action parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            text = parameters.get('text', '')

            self.logger.info(f"Speaking: {text}")

            # In a real implementation, this would call ROS 2 text-to-speech services
            # For simulation, we'll just wait and return success
            await asyncio.sleep(len(text.split()) * 0.2)  # Simulate speaking time based on text length

            return True
        except Exception as e:
            self.logger.error(f"Error in speak action: {str(e)}")
            return False

    async def _handle_stop(self, parameters: Dict[str, Any]) -> bool:
        """
        Handle stop action.

        Args:
            parameters: Action parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Stopping current operations")

            # In a real implementation, this would call ROS 2 stop services
            # For simulation, we'll just return success
            return True
        except Exception as e:
            self.logger.error(f"Error in stop action: {str(e)}")
            return False

    async def _handle_wait(self, parameters: Dict[str, Any]) -> bool:
        """
        Handle wait action.

        Args:
            parameters: Action parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            duration = parameters.get('duration', 1.0)  # Default to 1 second

            self.logger.info(f"Waiting for {duration} seconds")

            # Wait for the specified duration
            await asyncio.sleep(duration)

            return True
        except Exception as e:
            self.logger.error(f"Error in wait action: {str(e)}")
            return False

    async def cancel_execution(self) -> bool:
        """
        Cancel the current execution.

        Returns:
            True if successful, False otherwise
        """
        try:
            self.logger.info("Cancelling current execution")
            self.status = ActionSequencerStatus.IDLE
            self.current_plan_id = None
            return True
        except Exception as e:
            self.logger.error(f"Error cancelling execution: {str(e)}")
            return False

    async def get_execution_status(self) -> Dict[str, Any]:
        """
        Get the current execution status.

        Returns:
            Dictionary with execution status information
        """
        return {
            'status': self.status.value,
            'current_plan_id': self.current_plan_id,
            'current_action_index': self.current_action_index,
            'timestamp': time.time()
        }

    async def pause_execution(self) -> bool:
        """
        Pause the current execution.

        Returns:
            True if successful, False otherwise
        """
        try:
            if self.status == ActionSequencerStatus.EXECUTING:
                self.status = ActionSequencerStatus.PAUSED
                self.logger.info("Execution paused")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error pausing execution: {str(e)}")
            return False

    async def resume_execution(self) -> bool:
        """
        Resume a paused execution.

        Returns:
            True if successful, False otherwise
        """
        try:
            if self.status == ActionSequencerStatus.PAUSED:
                self.status = ActionSequencerStatus.EXECUTING
                self.logger.info("Execution resumed")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Error resuming execution: {str(e)}")
            return False