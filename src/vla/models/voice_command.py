"""
Voice Command model for VLA system.

This module defines the VoiceCommand data model.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
import uuid


class VoiceCommandStatus(Enum):
    """Status of a voice command."""
    PENDING = "pending"
    PROCESSED = "processed"
    FAILED = "failed"


@dataclass
class VoiceCommand:
    """
    Represents a voice command from a user.

    Attributes:
        id: Unique identifier for the command
        audio_data_path: Path to the audio file or reference to audio data
        transcription: Text transcription of the voice command
        timestamp: When the command was received
        confidence: Confidence score from Whisper API (0.0 to 1.0)
        status: Current status of the command
        error_message: Error message if status is FAILED
    """

    id: str
    audio_data_path: str
    transcription: str = ""
    timestamp: datetime = None
    confidence: float = 0.0
    status: VoiceCommandStatus = VoiceCommandStatus.PENDING
    error_message: Optional[str] = None

    def __post_init__(self):
        """Initialize default values."""
        if self.timestamp is None:
            self.timestamp = datetime.now()
        if self.id is None or self.id == "":
            self.id = str(uuid.uuid4())

    def is_valid_transcription(self, threshold: float = 0.85) -> bool:
        """Check if the transcription meets the confidence threshold."""
        return self.confidence >= threshold

    def to_dict(self) -> Dict[str, Any]:
        """Convert the voice command to a dictionary."""
        return {
            "id": self.id,
            "audio_data_path": self.audio_data_path,
            "transcription": self.transcription,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "confidence": self.confidence,
            "status": self.status.value,
            "error_message": self.error_message
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VoiceCommand':
        """Create a VoiceCommand from a dictionary."""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            audio_data_path=data["audio_data_path"],
            transcription=data.get("transcription", ""),
            timestamp=datetime.fromisoformat(data["timestamp"]) if data.get("timestamp") else datetime.now(),
            confidence=data.get("confidence", 0.0),
            status=VoiceCommandStatus(data.get("status", "pending")),
            error_message=data.get("error_message")
        )