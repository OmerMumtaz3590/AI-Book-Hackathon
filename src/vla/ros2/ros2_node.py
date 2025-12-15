"""
Base ROS 2 node for VLA system.

This module provides a base class for ROS 2 nodes used in the VLA system.
"""
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile
from std_msgs.msg import String
import threading
import time
from typing import Optional, Callable


class VLABaseNode(Node):
    """
    Base class for VLA system ROS 2 nodes.

    Provides common functionality for all VLA nodes.
    """

    def __init__(self, node_name: str):
        super().__init__(node_name)

        # Create a default publisher and subscriber for communication
        self.publisher = self.create_publisher(String, 'vla_messages', 10)
        self.subscription = self.create_subscription(
            String,
            'vla_commands',
            self.command_callback,
            10
        )

        # Timer for periodic tasks
        self.timer = self.create_timer(1.0, self.timer_callback)

        self.get_logger().info(f'VLA Base Node {node_name} initialized')

    def command_callback(self, msg):
        """Handle incoming commands."""
        self.get_logger().info(f'Received command: {msg.data}')

    def timer_callback(self):
        """Timer callback for periodic tasks."""
        pass

    def publish_message(self, message: str):
        """Publish a message to the VLA message topic."""
        msg = String()
        msg.data = message
        self.publisher.publish(msg)
        self.get_logger().info(f'Published message: {message}')


def initialize_ros2():
    """Initialize the ROS 2 context."""
    if not rclpy.ok():
        rclpy.init()


def shutdown_ros2():
    """Shutdown the ROS 2 context."""
    rclpy.shutdown()


def run_node(node_class, node_name: str):
    """
    Helper function to run a ROS 2 node.

    Args:
        node_class: The node class to instantiate
        node_name: Name for the node
    """
    initialize_ros2()
    node = node_class(node_name)

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        shutdown_ros2()