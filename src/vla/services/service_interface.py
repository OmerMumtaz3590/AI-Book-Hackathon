"""
Service interface definitions for VLA system.

This module defines interfaces for various services in the VLA system.
"""
from abc import ABC, abstractmethod
from typing import Any, Optional, Dict
from ..models.voice_command import VoiceCommand
from ..models.cognitive_plan import CognitivePlan


class IVoiceProcessingService(ABC):
    """Interface for voice processing services."""

    @abstractmethod
    async def process_audio(self, audio_path: str) -> VoiceCommand:
        """Process audio file and return a VoiceCommand object."""
        pass

    @abstractmethod
    async def transcribe_audio(self, audio_path: str) -> Dict[str, Any]:
        """Transcribe audio using Whisper API."""
        pass


class IPlanningService(ABC):
    """Interface for cognitive planning services."""

    @abstractmethod
    async def generate_plan(self, voice_command: VoiceCommand) -> CognitivePlan:
        """Generate a cognitive plan from a voice command."""
        pass

    @abstractmethod
    async def validate_plan(self, plan: CognitivePlan) -> bool:
        """Validate a cognitive plan before execution."""
        pass


class IExecutionService(ABC):
    """Interface for action execution services."""

    @abstractmethod
    async def execute_plan(self, plan: CognitivePlan) -> bool:
        """Execute a cognitive plan on the robot."""
        pass

    @abstractmethod
    async def execute_action(self, action_id: str) -> bool:
        """Execute a single ROS2 action."""
        pass