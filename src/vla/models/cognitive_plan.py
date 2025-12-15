"""
Cognitive Plan model for VLA system.

This module defines the CognitivePlan data model.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
import uuid
from .ros2_action import ROS2Action


class CognitivePlanStatus(Enum):
    """Status of a cognitive plan."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"


@dataclass
class CognitivePlan:
    """
    Represents a cognitive plan generated from a voice command.

    Attributes:
        id: Unique identifier for the plan
        voice_command_id: ID of the associated voice command
        plan_description: Natural language description of the plan
        action_sequence: List of ROS2Action objects to execute
        timestamp: When the plan was generated
        status: Current status of the plan
        execution_log: Log of execution results
    """

    id: str
    voice_command_id: str
    plan_description: str
    action_sequence: List[ROS2Action]
    timestamp: datetime = None
    status: CognitivePlanStatus = CognitivePlanStatus.PENDING
    execution_log: Optional[str] = None

    def __post_init__(self):
        """Initialize default values."""
        if self.timestamp is None:
            self.timestamp = datetime.now()
        if self.id is None or self.id == "":
            self.id = str(uuid.uuid4())
        if self.action_sequence is None:
            self.action_sequence = []

    def add_action(self, action: 'ROS2Action'):
        """Add an action to the action sequence."""
        self.action_sequence.append(action)

    def get_action_count(self) -> int:
        """Get the number of actions in the plan."""
        return len(self.action_sequence)

    def is_executable(self) -> bool:
        """Check if the plan has at least one action and is approved."""
        return self.get_action_count() > 0 and self.status == CognitivePlanStatus.APPROVED

    def to_dict(self) -> Dict[str, Any]:
        """Convert the cognitive plan to a dictionary."""
        return {
            "id": self.id,
            "voice_command_id": self.voice_command_id,
            "plan_description": self.plan_description,
            "action_sequence": [action.to_dict() for action in self.action_sequence],
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "status": self.status.value,
            "execution_log": self.execution_log
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CognitivePlan':
        """Create a CognitivePlan from a dictionary."""
        from .ros2_action import ROS2Action  # Import here to avoid circular dependency

        action_sequence = [ROS2Action.from_dict(action_data) for action_data in data.get("action_sequence", [])]

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            voice_command_id=data["voice_command_id"],
            plan_description=data["plan_description"],
            action_sequence=action_sequence,
            timestamp=datetime.fromisoformat(data["timestamp"]) if data.get("timestamp") else datetime.now(),
            status=CognitivePlanStatus(data.get("status", "pending")),
            execution_log=data.get("execution_log")
        )