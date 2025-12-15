"""
ROS2 Action model for VLA system.

This module defines the ROS2Action data model.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, Union
import uuid


class ROS2ActionStatus(Enum):
    """Status of a ROS2 action."""
    PENDING = "pending"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ROS2Action:
    """
    Represents a ROS2 action to be executed by the robot.

    Attributes:
        id: Unique identifier for the action
        cognitive_plan_id: ID of the associated cognitive plan
        action_type: Type of ROS2 action (e.g., "move_arm", "grip_object")
        parameters: Action-specific parameters as a dictionary
        execution_order: Order in which this action should be executed
        timeout: Maximum time to execute the action in seconds
        status: Current status of the action
        error_message: Error message if status is FAILED
        timestamp: When the action was created
    """

    id: str
    cognitive_plan_id: str
    action_type: str
    parameters: Dict[str, Any]
    execution_order: int
    timeout: float
    status: ROS2ActionStatus = ROS2ActionStatus.PENDING
    error_message: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self):
        """Initialize default values."""
        if self.timestamp is None:
            self.timestamp = datetime.now()
        if self.id is None or self.id == "":
            self.id = str(uuid.uuid4())

    def is_valid(self) -> bool:
        """Check if the action has valid parameters."""
        return (self.action_type and
                self.execution_order >= 0 and
                self.timeout > 0)

    def execute(self) -> bool:
        """Execute the action (placeholder implementation)."""
        # This would be implemented in the ROS2 execution module
        print(f"Executing action: {self.action_type} with parameters: {self.parameters}")
        return True

    def to_dict(self) -> Dict[str, Any]:
        """Convert the ROS2 action to a dictionary."""
        return {
            "id": self.id,
            "cognitive_plan_id": self.cognitive_plan_id,
            "action_type": self.action_type,
            "parameters": self.parameters,
            "execution_order": self.execution_order,
            "timeout": self.timeout,
            "status": self.status.value,
            "error_message": self.error_message,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ROS2Action':
        """Create a ROS2Action from a dictionary."""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            cognitive_plan_id=data["cognitive_plan_id"],
            action_type=data["action_type"],
            parameters=data.get("parameters", {}),
            execution_order=data.get("execution_order", 0),
            timeout=data.get("timeout", 10.0),
            status=ROS2ActionStatus(data.get("status", "pending")),
            error_message=data.get("error_message"),
            timestamp=datetime.fromisoformat(data["timestamp"]) if data.get("timestamp") else datetime.now()
        )