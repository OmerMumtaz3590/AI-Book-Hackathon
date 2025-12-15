"""
Humanoid Robot model for the VLA system.

This module defines the HumanoidRobot data model according to the data model specification.
"""

from enum import Enum
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import uuid


class HumanoidRobotStatus(Enum):
    """Status of the humanoid robot."""
    IDLE = "idle"
    EXECUTING = "executing"
    ERROR = "error"
    DISCONNECTED = "disconnected"


class ConnectionStatus(Enum):
    """Connection status of the humanoid robot."""
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


@dataclass
class HumanoidRobot:
    """
    Data model for a humanoid robot capable of manipulation tasks.

    Based on the data model specification in specs/5-vla-robot-integration/data-model.md
    """

    id: str
    name: str
    model: str
    status: HumanoidRobotStatus
    capabilities: List[str]
    ros2_namespace: str
    connection_status: ConnectionStatus
    created_at: datetime = None
    last_updated: datetime = None

    def __post_init__(self):
        """Initialize timestamps if not provided."""
        if self.created_at is None:
            self.created_at = datetime.now()
        if self.last_updated is None:
            self.last_updated = datetime.now()

    @classmethod
    def create(
        cls,
        name: str,
        model: str,
        capabilities: List[str],
        ros2_namespace: str,
        id: Optional[str] = None
    ) -> 'HumanoidRobot':
        """
        Create a new HumanoidRobot instance.

        Args:
            name: Robot name
            model: Robot model/type
            capabilities: List of capabilities the robot has
            ros2_namespace: ROS 2 namespace for the robot
            id: Optional ID, auto-generated if not provided

        Returns:
            HumanoidRobot instance
        """
        if id is None:
            id = str(uuid.uuid4())

        return cls(
            id=id,
            name=name,
            model=model,
            status=HumanoidRobotStatus.IDLE,
            capabilities=capabilities,
            ros2_namespace=ros2_namespace,
            connection_status=ConnectionStatus.DISCONNECTED
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the HumanoidRobot to a dictionary representation.

        Returns:
            Dictionary representation of the HumanoidRobot
        """
        return {
            "id": self.id,
            "name": self.name,
            "model": self.model,
            "status": self.status.value,
            "capabilities": self.capabilities,
            "ros2_namespace": self.ros2_namespace,
            "connection_status": self.connection_status.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'HumanoidRobot':
        """
        Create a HumanoidRobot from a dictionary representation.

        Args:
            data: Dictionary representation of the HumanoidRobot

        Returns:
            HumanoidRobot instance
        """
        return cls(
            id=data["id"],
            name=data["name"],
            model=data["model"],
            status=HumanoidRobotStatus(data["status"]),
            capabilities=data["capabilities"],
            ros2_namespace=data["ros2_namespace"],
            connection_status=ConnectionStatus(data["connection_status"]),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else None,
            last_updated=datetime.fromisoformat(data["last_updated"]) if data.get("last_updated") else None
        )

    def update_status(self, new_status: HumanoidRobotStatus):
        """
        Update the robot's status.

        Args:
            new_status: New status to set
        """
        self.status = new_status
        self.last_updated = datetime.now()

    def update_connection_status(self, new_connection_status: ConnectionStatus):
        """
        Update the robot's connection status.

        Args:
            new_connection_status: New connection status to set
        """
        self.connection_status = new_connection_status
        self.last_updated = datetime.now()

    def can_perform_action(self, action_type: str) -> bool:
        """
        Check if the robot can perform a specific action based on its capabilities.

        Args:
            action_type: Type of action to check

        Returns:
            True if the robot can perform the action, False otherwise
        """
        return action_type in self.capabilities