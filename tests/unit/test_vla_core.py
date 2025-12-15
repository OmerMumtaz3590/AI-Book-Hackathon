"""
Unit tests for VLA core functionality.

This module tests the core components of the VLA system including:
- Voice processing functionality
- Cognitive planning services
- Action execution components
- VLA pipeline orchestration
"""
import asyncio
import os
import tempfile
from unittest.mock import Mock, patch, AsyncMock
import pytest
from pathlib import Path

from src.vla.models.voice_command import VoiceCommand, VoiceCommandStatus
from src.vla.models.cognitive_plan import CognitivePlan, CognitivePlanStatus
from src.vla.models.ros2_action import ROS2Action, ROS2ActionStatus
from src.vla.services.whisper_service import WhisperService
from src.vla.services.cognitive_planning import CognitivePlanningService
from src.vla.core.vla_pipeline import VLAPipeline
from src.vla.utils.errors import VoiceProcessingError, PlanningError, ExecutionError


class TestVoiceCommandModel:
    """Test cases for VoiceCommand model."""

    def test_voice_command_initialization(self):
        """Test basic VoiceCommand initialization."""
        vc = VoiceCommand(
            id="test-id",
            audio_data_path="test.wav",
            transcription="test transcription",
            confidence=0.9
        )

        assert vc.id == "test-id"
        assert vc.audio_data_path == "test.wav"
        assert vc.transcription == "test transcription"
        assert vc.confidence == 0.9
        assert vc.status == VoiceCommandStatus.PENDING

    def test_is_valid_transcription(self):
        """Test transcription validation."""
        vc = VoiceCommand(
            id="test-id",
            audio_data_path="test.wav",
            transcription="test",
            confidence=0.9
        )

        # Should be valid with high confidence
        assert vc.is_valid_transcription(threshold=0.8) is True

        # Should be invalid with low confidence
        assert vc.is_valid_transcription(threshold=0.95) is False

    def test_voice_command_to_dict(self):
        """Test VoiceCommand serialization to dict."""
        vc = VoiceCommand(
            id="test-id",
            audio_data_path="test.wav",
            transcription="test transcription",
            confidence=0.9
        )

        data = vc.to_dict()
        assert data["id"] == "test-id"
        assert data["transcription"] == "test transcription"
        assert data["confidence"] == 0.9

    def test_voice_command_from_dict(self):
        """Test VoiceCommand deserialization from dict."""
        data = {
            "id": "test-id",
            "audio_data_path": "test.wav",
            "transcription": "test transcription",
            "confidence": 0.9,
            "status": "processed",
            "timestamp": "2025-12-07T10:30:00.123456"
        }

        vc = VoiceCommand.from_dict(data)
        assert vc.id == "test-id"
        assert vc.transcription == "test transcription"
        assert vc.confidence == 0.9


class TestCognitivePlanModel:
    """Test cases for CognitivePlan model."""

    def test_cognitive_plan_initialization(self):
        """Test basic CognitivePlan initialization."""
        plan = CognitivePlan(
            id="plan-id",
            voice_command_id="vc-id",
            plan_description="test plan",
            action_sequence=[]
        )

        assert plan.id == "plan-id"
        assert plan.voice_command_id == "vc-id"
        assert plan.plan_description == "test plan"
        assert plan.action_sequence == []
        assert plan.status == CognitivePlanStatus.PENDING

    def test_add_action(self):
        """Test adding actions to a plan."""
        plan = CognitivePlan(
            id="plan-id",
            voice_command_id="vc-id",
            plan_description="test plan",
            action_sequence=[]
        )

        action = ROS2Action(
            id="action-id",
            cognitive_plan_id="plan-id",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=0,
            timeout=10.0
        )

        plan.add_action(action)
        assert len(plan.action_sequence) == 1
        assert plan.action_sequence[0] == action

    def test_get_action_count(self):
        """Test counting actions in a plan."""
        plan = CognitivePlan(
            id="plan-id",
            voice_command_id="vc-id",
            plan_description="test plan",
            action_sequence=[]
        )

        assert plan.get_action_count() == 0

        action = ROS2Action(
            id="action-id",
            cognitive_plan_id="plan-id",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=0,
            timeout=10.0
        )

        plan.add_action(action)
        assert plan.get_action_count() == 1


class TestROS2ActionModel:
    """Test cases for ROS2Action model."""

    def test_ros2_action_initialization(self):
        """Test basic ROS2Action initialization."""
        action = ROS2Action(
            id="action-id",
            cognitive_plan_id="plan-id",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=0,
            timeout=10.0
        )

        assert action.id == "action-id"
        assert action.cognitive_plan_id == "plan-id"
        assert action.action_type == "move_to"
        assert action.parameters == {"target": "location"}
        assert action.execution_order == 0
        assert action.timeout == 10.0
        assert action.status == ROS2ActionStatus.PENDING

    def test_is_valid(self):
        """Test action validation."""
        # Valid action
        action = ROS2Action(
            id="action-id",
            cognitive_plan_id="plan-id",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=0,
            timeout=10.0
        )

        assert action.is_valid() is True

        # Invalid action with negative execution order
        invalid_action = ROS2Action(
            id="action-id",
            cognitive_plan_id="plan-id",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=-1,
            timeout=10.0
        )

        assert invalid_action.is_valid() is False

        # Invalid action with zero timeout
        invalid_action2 = ROS2Action(
            id="action-id",
            cognitive_plan_id="plan-id",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=0,
            timeout=0.0
        )

        assert invalid_action2.is_valid() is False

    def test_to_dict(self):
        """Test ROS2Action serialization."""
        action = ROS2Action(
            id="action-id",
            cognitive_plan_id="plan-id",
            action_type="move_to",
            parameters={"target": "location"},
            execution_order=0,
            timeout=10.0
        )

        data = action.to_dict()
        assert data["id"] == "action-id"
        assert data["action_type"] == "move_to"
        assert data["parameters"]["target"] == "location"
        assert data["execution_order"] == 0
        assert data["timeout"] == 10.0


class TestWhisperService:
    """Test cases for WhisperService."""

    @pytest.mark.asyncio
    async def test_process_audio_file_success(self):
        """Test successful audio file processing."""
        # Create a mock service
        service = WhisperService()

        # Create a temporary audio file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_file.write(b"fake audio data")
            temp_path = temp_file.name

        try:
            # Mock the _transcribe_audio method to return a successful response
            with patch.object(service, '_transcribe_audio', new_callable=AsyncMock) as mock_transcribe:
                mock_transcribe.return_value = {
                    'text': 'test transcription',
                    'confidence': 0.9
                }

                # Call the method
                result = await service.process_audio_file(temp_path)

                # Verify the result
                assert result.transcription == 'test transcription'
                assert result.confidence == 0.9
                assert result.status == VoiceCommandStatus.PROCESSED

        finally:
            # Clean up the temporary file
            os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_process_audio_file_not_found(self):
        """Test audio file processing with non-existent file."""
        service = WhisperService()

        # Call with non-existent file
        result = await service.process_audio_file("/nonexistent/file.wav")

        # Should return a failed voice command
        assert result.status == VoiceCommandStatus.FAILED
        assert "does not exist" in result.error_message

    @pytest.mark.asyncio
    async def test_transcribe_audio_api_call(self):
        """Test that _transcribe_audio makes the expected API call."""
        service = WhisperService()

        # Mock the OpenAI API call
        with patch('src.vla.services.whisper_service.openai') as mock_openai:
            mock_response = Mock()
            mock_response.text = "transcribed text"
            mock_openai.Audio.transcribe.return_value = mock_response

            result = await service._transcribe_audio("test.wav", "en")

            # Verify API call was made correctly
            mock_openai.Audio.transcribe.assert_called_once()
            assert result['text'] == "transcribed text"


class TestCognitivePlanningService:
    """Test cases for CognitivePlanningService."""

    @pytest.mark.asyncio
    async def test_generate_plan_success(self):
        """Test successful plan generation."""
        service = CognitivePlanningService()

        # Create a voice command
        voice_command = VoiceCommand(
            id="vc-test",
            audio_data_path="test.wav",
            transcription="pick up the red block",
            status=VoiceCommandStatus.PROCESSED
        )

        # Mock the LLM call
        with patch.object(service, '_generate_action_sequence', new_callable=AsyncMock) as mock_gen:
            mock_gen.return_value = ("Test plan description", [])

            result = await service.generate_plan(voice_command)

            assert result.voice_command_id == "vc-test"
            assert result.plan_description == "Test plan description"
            assert result.status == CognitivePlanStatus.APPROVED

    @pytest.mark.asyncio
    async def test_generate_plan_failed_voice_command(self):
        """Test plan generation with failed voice command."""
        service = CognitivePlanningService()

        # Create a failed voice command
        voice_command = VoiceCommand(
            id="vc-test",
            audio_data_path="test.wav",
            transcription="",
            status=VoiceCommandStatus.FAILED
        )

        result = await service.generate_plan(voice_command)

        # Should return a rejected plan
        assert result.status == CognitivePlanStatus.REJECTED

    @pytest.mark.asyncio
    async def test_validate_plan_empty_actions(self):
        """Test plan validation with empty action sequence."""
        service = CognitivePlanningService()

        plan = CognitivePlan(
            id="plan-id",
            voice_command_id="vc-id",
            plan_description="test plan",
            action_sequence=[]
        )

        result = await service.validate_plan(plan)

        assert result['is_valid'] is False
        assert 'Plan has no actions' in result['issues']

    @pytest.mark.asyncio
    async def test_validate_plan_invalid_action(self):
        """Test plan validation with invalid action."""
        service = CognitivePlanningService()

        # Create a plan with an invalid action
        invalid_action = ROS2Action(
            id="action-id",
            cognitive_plan_id="plan-id",
            action_type="invalid_type",
            parameters={},
            execution_order=0,
            timeout=-1.0  # Invalid timeout
        )

        plan = CognitivePlan(
            id="plan-id",
            voice_command_id="vc-id",
            plan_description="test plan",
            action_sequence=[invalid_action]
        )

        result = await service.validate_plan(plan)

        assert result['is_valid'] is False
        assert len(result['issues']) > 0


class TestVLAPipeline:
    """Test cases for VLAPipeline."""

    @pytest.mark.asyncio
    async def test_initialize_success(self):
        """Test successful pipeline initialization."""
        pipeline = VLAPipeline()

        # Mock the robot interface connection
        with patch.object(pipeline.robot_interface, 'connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = True

            success = await pipeline.initialize()

            assert success is True
            assert pipeline.is_initialized is True
            assert pipeline.pipeline_status == "ready"

    @pytest.mark.asyncio
    async def test_initialize_failure(self):
        """Test pipeline initialization failure."""
        pipeline = VLAPipeline()

        # Mock the robot interface connection to fail
        with patch.object(pipeline.robot_interface, 'connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = False

            success = await pipeline.initialize()

            assert success is False
            assert pipeline.is_initialized is False
            assert pipeline.pipeline_status == "error"

    @pytest.mark.asyncio
    async def test_process_voice_command_success(self):
        """Test successful voice command processing."""
        pipeline = VLAPipeline()

        # Mock the whisper service
        with patch.object(pipeline.whisper_service, 'process_audio_file', new_callable=AsyncMock) as mock_process:
            mock_voice_command = VoiceCommand(
                id="vc-test",
                audio_data_path="test.wav",
                transcription="test command",
                confidence=0.9,
                status=VoiceCommandStatus.PROCESSED
            )
            mock_process.return_value = mock_voice_command

            result = await pipeline.process_voice_command("test.wav")

            assert result.transcription == "test command"
            assert result.confidence == 0.9

    @pytest.mark.asyncio
    async def test_generate_cognitive_plan_success(self):
        """Test successful cognitive plan generation."""
        pipeline = VLAPipeline()

        voice_command = VoiceCommand(
            id="vc-test",
            audio_data_path="test.wav",
            transcription="pick up the block",
            confidence=0.9,
            status=VoiceCommandStatus.PROCESSED
        )

        # Mock the planning service
        with patch.object(pipeline.planning_service, 'generate_plan', new_callable=AsyncMock) as mock_gen:
            mock_plan = CognitivePlan(
                id="plan-test",
                voice_command_id="vc-test",
                plan_description="test plan",
                action_sequence=[],
                status=CognitivePlanStatus.APPROVED
            )
            mock_gen.return_value = mock_plan

            result = await pipeline.generate_cognitive_plan(voice_command)

            assert result.id == "plan-test"
            assert result.voice_command_id == "vc-test"


class TestErrorHandling:
    """Test cases for error handling."""

    def test_voice_processing_error(self):
        """Test VoiceProcessingError creation."""
        error = VoiceProcessingError("Test error message")
        assert "Test error message" in str(error)

    def test_planning_error(self):
        """Test PlanningError creation."""
        error = PlanningError("Test planning error")
        assert "Test planning error" in str(error)

    def test_execution_error(self):
        """Test ExecutionError creation."""
        error = ExecutionError("Test execution error")
        assert "Test execution error" in str(error)


if __name__ == '__main__':
    pytest.main([__file__])