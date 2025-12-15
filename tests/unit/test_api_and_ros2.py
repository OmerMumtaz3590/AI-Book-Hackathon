"""
Unit tests for VLA API and ROS2 components.

This module tests:
- API endpoints and controllers
- ROS2 communication and action sequencing
- Robot interface functionality
"""
import asyncio
from unittest.mock import Mock, patch, AsyncMock, MagicMock
import pytest
from pathlib import Path
from datetime import datetime

from src.vla.api.voice_api import VoiceAPI
from src.vla.api.planning_api import PlanningAPI, PlanningAPI as PlanningAPIInstance
from src.vla.api.action_api import ActionAPI, RobotAPI
from src.vla.ros2.action_sequencer import ActionSequencer, ExecutionResult
from src.vla.ros2.robot_interface import RobotInterface
from src.vla.models.voice_command import VoiceCommand, VoiceCommandStatus
from src.vla.models.cognitive_plan import CognitivePlan, CognitivePlanStatus
from src.vla.models.ros2_action import ROS2Action, ROS2ActionStatus
from src.vla.models.humanoid_robot import HumanoidRobot, HumanoidRobotStatus
from src.vla.utils.errors import VLAError, ExecutionError, RobotConnectionError


class TestVoiceAPI:
    """Test cases for VoiceAPI class."""

    @pytest.mark.asyncio
    async def test_process_voice_endpoint_success(self):
        """Test successful voice processing endpoint."""
        api = VoiceAPI()

        # Mock the upload file
        mock_file = Mock()
        mock_file.filename = "test.wav"
        mock_file.read = AsyncMock(return_value=b"audio_content")

        # Mock the whisper service
        with patch.object(api.whisper_service, 'process_audio_file', new_callable=AsyncMock) as mock_process:
            mock_voice_command = VoiceCommand(
                id="test-id",
                audio_data_path="temp.wav",
                transcription="test transcription",
                confidence=0.9,
                status=VoiceCommandStatus.PROCESSED
            )
            mock_process.return_value = mock_voice_command

            # Mock audio processor
            with patch('src.vla.api.voice_api.audio_processor') as mock_audio_proc:
                mock_audio_proc.preprocess_for_whisper.return_value = "preprocessed.wav"

                # Call the endpoint
                result = await api.process_voice_endpoint(mock_file, "en")

                # Verify result
                assert result['id'] == "test-id"
                assert result['transcription'] == "test transcription"
                assert result['confidence'] == 0.9

    @pytest.mark.asyncio
    async def test_validate_audio_file_success(self):
        """Test audio file validation."""
        api = VoiceAPI()

        # Create a mock file with valid extension
        mock_file = Mock()
        mock_file.filename = "test.mp3"

        # Should not raise an exception for valid file
        try:
            await api.validate_audio_file(mock_file)
        except Exception:
            pytest.fail("validate_audio_file raised an exception for valid file")

    @pytest.mark.asyncio
    async def test_validate_audio_file_invalid_extension(self):
        """Test validation of invalid audio extension."""
        api = VoiceAPI()

        # Create a mock file with invalid extension
        mock_file = Mock()
        mock_file.filename = "test.txt"

        # Should raise an HTTPException for invalid extension
        with pytest.raises(Exception):  # HTTPException in FastAPI context
            await api.validate_audio_file(mock_file)


class TestPlanningAPI:
    """Test cases for PlanningAPI class."""

    @pytest.mark.asyncio
    async def test_generate_plan_endpoint_success(self):
        """Test successful plan generation endpoint."""
        api = PlanningAPIInstance()

        # Mock the request body
        mock_request = AsyncMock()
        mock_request.json = AsyncMock(return_value={
            "voice_command_id": "vc-123",
            "transcription": "pick up the red block",
            "robot_capabilities": ["arm_manipulation", "mobile_base"]
        })

        # Mock the planning service
        with patch.object(api.planning_service, 'generate_plan', new_callable=AsyncMock) as mock_gen:
            mock_plan = CognitivePlan(
                id="plan-123",
                voice_command_id="vc-123",
                plan_description="pick up red block",
                action_sequence=[],
                status=CognitivePlanStatus.APPROVED
            )
            mock_gen.return_value = mock_plan

            # Mock the validation service
            with patch.object(api.planning_service, 'validate_transcription_quality', new_callable=AsyncMock) as mock_validate:
                mock_validate.return_value = True

                result = await api.generate_plan_endpoint(mock_request)

                assert result['id'] == "plan-123"
                assert result['voice_command_id'] == "vc-123"

    @pytest.mark.asyncio
    async def test_validate_plan_endpoint(self):
        """Test plan validation endpoint."""
        api = PlanningAPIInstance()

        # Mock the request body
        mock_request = AsyncMock()
        mock_request.json = AsyncMock(return_value={
            "plan_id": "plan-123",
            "action_sequence": [
                {
                    "action_type": "move_to",
                    "parameters": {"target_location": "kitchen"},
                    "execution_order": 0,
                    "timeout": 10.0
                }
            ]
        })

        # Mock the validation service
        with patch.object(api.planning_service, 'validate_plan', new_callable=AsyncMock) as mock_validate:
            mock_validate.return_value = {
                'is_valid': True,
                'issues': [],
                'suggestions': []
            }

            result = await api.validate_plan_endpoint(mock_request)

            assert result['plan_id'] == "plan-123"
            assert result['is_valid'] is True


class TestActionAPI:
    """Test cases for ActionAPI class."""

    @pytest.mark.asyncio
    async def test_execute_actions_endpoint_success(self):
        """Test successful action execution endpoint."""
        api = ActionAPI()

        # Mock the request
        mock_request = AsyncMock()
        mock_request.json = AsyncMock(return_value={
            "plan_id": "plan-123",
            "action_sequence": [
                {
                    "action_type": "move_to",
                    "parameters": {"target_location": "kitchen"},
                    "execution_order": 0,
                    "timeout": 10.0
                }
            ],
            "robot_id": "robot-01"
        })

        # Mock the action sequencer
        with patch.object(api.action_sequencer, 'execute_plan', new_callable=AsyncMock) as mock_execute:
            mock_result = ExecutionResult(
                success=True,
                completed_actions=1,
                total_actions=1,
                execution_log="Action completed successfully"
            )
            mock_execute.return_value = mock_result

            result = await api.execute_actions_endpoint(mock_request)

            assert result['status'] == 'completed'
            assert result['completed_actions'] == 1

    @pytest.mark.asyncio
    async def test_get_action_status_endpoint(self):
        """Test getting action execution status."""
        api = ActionAPI()

        # Add a mock execution to active executions
        mock_result = ExecutionResult(
            success=True,
            completed_actions=1,
            total_actions=1,
            execution_log="Action completed successfully"
        )
        api.active_executions["exec-123"] = {
            'plan_id': 'plan-123',
            'robot_id': 'robot-01',
            'actions': [{'action_type': 'move_to', 'parameters': {'target': 'kitchen'}}],
            'result': mock_result,
            'status': 'completed',
            'timestamp': 1234567890
        }

        result = await api.get_action_status_endpoint("exec-123")

        assert result['execution_id'] == 'exec-123'
        assert result['overall_status'] == 'completed'


class TestRobotAPI:
    """Test cases for RobotAPI class."""

    @pytest.mark.asyncio
    async def test_get_robot_list_endpoint(self):
        """Test getting robot list."""
        api = RobotAPI()

        # Mock the robot interface
        with patch.object(api.robot_interface, 'get_robot_status', new_callable=AsyncMock) as mock_get_status:
            mock_robot = HumanoidRobot(
                id="robot-01",
                name="TestRobot",
                model="Humanoid Model X",
                status=HumanoidRobotStatus.IDLE,
                capabilities=["arm_manipulation", "camera_vision"],
                ros2_namespace="/robot",
                connection_status="connected"
            )
            mock_get_status.return_value = mock_robot

            result = await api.get_robot_list_endpoint()

            assert len(result['robots']) == 1
            assert result['robots'][0]['name'] == 'TestRobot'
            assert result['robots'][0]['status'] == 'idle'


class TestActionSequencer:
    """Test cases for ActionSequencer class."""

    @pytest.mark.asyncio
    async def test_execute_plan_success(self):
        """Test successful plan execution."""
        sequencer = ActionSequencer()

        # Create a mock cognitive plan
        action = ROS2Action(
            id="action-01",
            cognitive_plan_id="plan-123",
            action_type="move_to",
            parameters={"target_location": "kitchen"},
            execution_order=0,
            timeout=10.0,
            status=ROS2ActionStatus.PENDING
        )

        plan = CognitivePlan(
            id="plan-123",
            voice_command_id="vc-123",
            plan_description="Test plan",
            action_sequence=[action],
            status=CognitivePlanStatus.APPROVED
        )

        # Mock the action execution
        with patch.object(sequencer, '_execute_single_action', new_callable=AsyncMock) as mock_execute_action:
            mock_execute_action.return_value = True

            result = await sequencer.execute_plan(plan)

            assert result.success is True
            assert result.completed_actions == 1
            assert result.total_actions == 1

    @pytest.mark.asyncio
    async def test_execute_single_action(self):
        """Test executing a single action."""
        sequencer = ActionSequencer()

        # Create a mock action
        action = ROS2Action(
            id="action-01",
            cognitive_plan_id="plan-123",
            action_type="move_to",
            parameters={"target_location": "kitchen"},
            execution_order=0,
            timeout=10.0,
            status=ROS2ActionStatus.PENDING
        )

        # Mock the specific action handler
        with patch.object(sequencer, '_handle_move_to', new_callable=AsyncMock) as mock_handler:
            mock_handler.return_value = True

            success = await sequencer._execute_single_action(action)

            assert success is True
            mock_handler.assert_called_once_with({"target_location": "kitchen"})

    @pytest.mark.asyncio
    async def test_get_execution_status(self):
        """Test getting execution status."""
        sequencer = ActionSequencer()
        sequencer.status = sequencer.ActionSequencerStatus.EXECUTING
        sequencer.current_plan_id = "plan-123"
        sequencer.current_action_index = 5

        status = await sequencer.get_execution_status()

        assert status['status'] == 'executing'
        assert status['current_plan_id'] == 'plan-123'
        assert status['current_action_index'] == 5

    @pytest.mark.asyncio
    async def test_pause_and_resume_execution(self):
        """Test pausing and resuming execution."""
        sequencer = ActionSequencer()
        sequencer.status = sequencer.ActionSequencerStatus.EXECUTING

        # Test pause
        paused = await sequencer.pause_execution()
        assert paused is True
        assert sequencer.status.value == 'paused'

        # Test resume
        resumed = await sequencer.resume_execution()
        assert resumed is True
        assert sequencer.status.value == 'executing'


class TestRobotInterface:
    """Test cases for RobotInterface class."""

    @pytest.mark.asyncio
    async def test_connect_success(self):
        """Test successful robot connection."""
        robot_interface = RobotInterface(robot_name="test_robot")

        connected = await robot_interface.connect()

        assert connected is True
        assert robot_interface.is_connected is True
        assert robot_interface.robot_status.value in ['idle', 'ready']  # Depends on simulation

    @pytest.mark.asyncio
    async def test_disconnect(self):
        """Test robot disconnection."""
        robot_interface = RobotInterface(robot_name="test_robot")

        # Connect first
        await robot_interface.connect()
        assert robot_interface.is_connected is True

        # Disconnect
        disconnected = await robot_interface.disconnect()
        assert disconnected is True
        assert robot_interface.is_connected is False
        assert robot_interface.robot_status.value == 'disconnected'

    @pytest.mark.asyncio
    async def test_get_robot_status(self):
        """Test getting robot status."""
        robot_interface = RobotInterface(robot_name="test_robot")
        await robot_interface.connect()

        robot = await robot_interface.get_robot_status()

        assert isinstance(robot, HumanoidRobot)
        assert robot.name == "test_robot"
        assert robot.id == "robot_test_robot"

    @pytest.mark.asyncio
    async def test_execute_action(self):
        """Test executing a robot action."""
        robot_interface = RobotInterface(robot_name="test_robot")
        await robot_interface.connect()

        success = await robot_interface.execute_action("move_to", {"target_location": "kitchen"})

        # Success depends on simulation, but shouldn't raise an exception
        assert isinstance(success, bool)

    @pytest.mark.asyncio
    async def test_get_robot_capabilities(self):
        """Test getting robot capabilities."""
        robot_interface = RobotInterface(robot_name="test_robot")
        await robot_interface.connect()

        capabilities = await robot_interface.get_robot_capabilities()

        assert isinstance(capabilities, list)
        assert len(capabilities) > 0
        assert "arm_manipulation" in capabilities

    @pytest.mark.asyncio
    async def test_get_robot_telemetry(self):
        """Test getting robot telemetry."""
        robot_interface = RobotInterface(robot_name="test_robot")
        await robot_interface.connect()

        telemetry = await robot_interface.get_robot_telemetry()

        assert isinstance(telemetry, dict)
        assert "timestamp" in telemetry
        assert "battery_level" in telemetry
        assert "position" in telemetry

    @pytest.mark.asyncio
    async def test_emergency_stop(self):
        """Test emergency stop functionality."""
        robot_interface = RobotInterface(robot_name="test_robot")

        success = await robot_interface.emergency_stop()

        # Should return a boolean indicating success
        assert isinstance(success, bool)


class TestModels:
    """Test cases for data models."""

    def test_voice_command_model(self):
        """Test VoiceCommand model functionality."""
        vc = VoiceCommand(
            id="vc-123",
            audio_data_path="test.wav",
            transcription="test command",
            confidence=0.9,
            status=VoiceCommandStatus.PROCESSED
        )

        # Test to_dict and from_dict
        data = vc.to_dict()
        assert data["id"] == "vc-123"
        assert data["transcription"] == "test command"
        assert data["confidence"] == 0.9

        # Test is_valid_transcription
        assert vc.is_valid_transcription(threshold=0.8) is True
        assert vc.is_valid_transcription(threshold=0.95) is False

    def test_cognitive_plan_model(self):
        """Test CognitivePlan model functionality."""
        plan = CognitivePlan(
            id="plan-123",
            voice_command_id="vc-123",
            plan_description="test plan",
            action_sequence=[]
        )

        # Test to_dict
        data = plan.to_dict()
        assert data["id"] == "plan-123"
        assert data["voice_command_id"] == "vc-123"
        assert data["plan_description"] == "test plan"

        # Test adding actions
        action = ROS2Action(
            id="action-1",
            cognitive_plan_id="plan-123",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=0,
            timeout=10.0
        )
        plan.add_action(action)
        assert len(plan.action_sequence) == 1

    def test_ros2_action_model(self):
        """Test ROS2Action model functionality."""
        action = ROS2Action(
            id="action-123",
            cognitive_plan_id="plan-123",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=0,
            timeout=10.0
        )

        # Test is_valid
        assert action.is_valid() is True

        # Test to_dict
        data = action.to_dict()
        assert data["id"] == "action-123"
        assert data["action_type"] == "move_to"
        assert data["parameters"]["target"] == "location"

        # Test invalid action (negative timeout)
        invalid_action = ROS2Action(
            id="action-124",
            cognitive_plan_id="plan-123",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=0,
            timeout=-5.0  # Invalid timeout
        )
        assert invalid_action.is_valid() is False

    def test_humanoid_robot_model(self):
        """Test HumanoidRobot model functionality."""
        robot = HumanoidRobot(
            id="robot-123",
            name="TestRobot",
            model="Humanoid X",
            status=HumanoidRobotStatus.IDLE,
            capabilities=["arm", "camera"],
            ros2_namespace="/robot",
            connection_status="connected"
        )

        # Test to_dict
        data = robot.to_dict()
        assert data["id"] == "robot-123"
        assert data["name"] == "TestRobot"
        assert data["status"] == "idle"
        assert "arm" in data["capabilities"]


class TestErrorHandling:
    """Test error handling in various components."""

    @pytest.mark.asyncio
    async def test_voice_api_error_handling(self):
        """Test error handling in voice API."""
        api = VoiceAPI()

        # Mock file with oversized content
        mock_file = Mock()
        mock_file.filename = "test.mp3"
        mock_file.read = AsyncMock(return_value=b"x" * (26 * 1024 * 1024))  # 26MB, over limit

        # Should handle oversized file gracefully
        with pytest.raises(Exception):  # Should raise HTTPException for oversized file
            await api.process_voice_endpoint(mock_file, "en")

    @pytest.mark.asyncio
    async def test_planning_api_error_handling(self):
        """Test error handling in planning API."""
        api = PlanningAPIInstance()

        # Mock request with empty transcription
        mock_request = AsyncMock()
        mock_request.json = AsyncMock(return_value={
            "voice_command_id": "vc-123",
            "transcription": "",  # Empty transcription
            "robot_capabilities": ["arm_manipulation"]
        })

        # Should handle empty transcription
        with pytest.raises(Exception):  # Should raise HTTPException for empty transcription
            await api.generate_plan_endpoint(mock_request)

    @pytest.mark.asyncio
    async def test_action_sequencer_error_handling(self):
        """Test error handling in action sequencer."""
        sequencer = ActionSequencer()

        # Create a plan with an unsupported action type
        action = ROS2Action(
            id="action-1",
            cognitive_plan_id="plan-123",
            action_type="unsupported_action",
            parameters={},
            execution_order=0,
            timeout=10.0
        )

        plan = CognitivePlan(
            id="plan-123",
            voice_command_id="vc-123",
            plan_description="Test plan",
            action_sequence=[action],
            status=CognitivePlanStatus.APPROVED
        )

        # Execute should handle unsupported action gracefully
        result = await sequencer.execute_plan(plan)

        # Should still complete (even if with errors)
        assert isinstance(result, ExecutionResult)


if __name__ == '__main__':
    pytest.main([__file__])