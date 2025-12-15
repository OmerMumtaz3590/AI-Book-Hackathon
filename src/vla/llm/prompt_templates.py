"""
Prompt templates for LLM-based cognitive planning in VLA system.

This module provides standardized prompt templates for converting natural language
commands into ROS 2 action sequences.
"""
from typing import List, Dict, Any, Optional


class PromptTemplates:
    """Class containing prompt templates for various LLM tasks."""

    @staticmethod
    def get_action_planning_template() -> str:
        """
        Get the template for converting natural language to action sequences.

        Returns:
            Prompt template string
        """
        return """
You are a helpful assistant that converts natural language commands into sequences of robot actions.
The robot is a humanoid robot with standard manipulation capabilities.
Respond with a JSON object containing 'plan_description' and 'actions' array.
Each action should have 'action_type', 'parameters', and 'execution_order'.
Use only the action types: 'move_to', 'detect_object', 'grasp_object', 'manipulate_object', 'release_object', 'rotate', 'speak', 'stop', 'wait'.
Return ONLY the JSON, no other text.

Example command: "Pick up the red block and place it on the table"
Example response:
{{
  "plan_description": "Pick up the red block and place it on the table",
  "actions": [
    {{
      "action_type": "detect_object",
      "parameters": {{"object_type": "red block", "color": "red", "shape": "block"}},
      "execution_order": 0,
      "timeout": 10.0
    }},
    {{
      "action_type": "move_to",
      "parameters": {{"target_location": "near red block", "approach_angle": 0}},
      "execution_order": 1,
      "timeout": 15.0
    }},
    {{
      "action_type": "grasp_object",
      "parameters": {{"object_id": "red block", "grasp_type": "pinch"}},
      "execution_order": 2,
      "timeout": 10.0
    }},
    {{
      "action_type": "move_to",
      "parameters": {{"target_location": "table"}},
      "execution_order": 3,
      "timeout": 15.0
    }},
    {{
      "action_type": "release_object",
      "parameters": {{"object_id": "red block"}},
      "execution_order": 4,
      "timeout": 5.0
    }}
  ]
}}
"""

    @staticmethod
    def get_object_detection_template(object_type: str, location: str = "environment") -> str:
        """
        Get a template for object detection prompts.

        Args:
            object_type: Type of object to detect
            location: Location to search for the object

        Returns:
            Prompt template string
        """
        return f"""
The robot needs to detect a {object_type} in the {location}.
Generate a detection plan as JSON with 'detection_strategy' and 'parameters'.
The detection strategy should be appropriate for the object type.
Return ONLY the JSON, no other text.
"""

    @staticmethod
    def get_manipulation_template(object_type: str, action: str, target: str = "") -> str:
        """
        Get a template for object manipulation prompts.

        Args:
            object_type: Type of object to manipulate
            action: Action to perform (e.g., "pick up", "move", "place")
            target: Target location or destination (optional)

        Returns:
            Prompt template string
        """
        target_desc = f" to {target}" if target else ""
        return f"""
The robot needs to {action} the {object_type}{target_desc}.
Generate a manipulation plan as JSON with 'manipulation_strategy', 'grip_type', and 'parameters'.
Consider the object's properties (size, weight, fragility) in the strategy.
Return ONLY the JSON, no other text.
"""

    @staticmethod
    def get_navigation_template(destination: str, obstacles: Optional[List[str]] = None) -> str:
        """
        Get a template for navigation prompts.

        Args:
            destination: Target destination
            obstacles: List of obstacles to avoid (optional)

        Returns:
            Prompt template string
        """
        obstacles_desc = f" avoiding obstacles: {', '.join(obstacles)}" if obstacles else ""
        return f"""
The robot needs to navigate to {destination}{obstacles_desc}.
Generate a navigation plan as JSON with 'path_strategy', 'waypoints', and 'safety_measures'.
Consider safe navigation practices and obstacle avoidance.
Return ONLY the JSON, no other text.
"""

    @staticmethod
    def get_error_recovery_template(error_type: str, context: str) -> str:
        """
        Get a template for error recovery prompts.

        Args:
            error_type: Type of error that occurred
            context: Context of the error

        Returns:
            Prompt template string
        """
        return f"""
An error occurred: {error_type} in the context of {context}.
Generate a recovery plan as JSON with 'recovery_strategy' and 'alternative_actions'.
The plan should help the robot recover from the error and continue the task if possible.
Return ONLY the JSON, no other text.
"""

    @staticmethod
    def get_safety_validation_template(action_sequence: List[Dict[str, Any]]) -> str:
        """
        Get a template for safety validation prompts.

        Args:
            action_sequence: Sequence of actions to validate for safety

        Returns:
            Prompt template string
        """
        return f"""
Validate the following action sequence for safety:
{action_sequence}

Check for potential safety issues like:
- Collision risks
- Unstable object manipulation
- Unsafe navigation paths
- Actions beyond robot capabilities

Return a JSON object with 'is_safe' (boolean), 'safety_issues' (array), and 'safety_recommendations' (array).
Return ONLY the JSON, no other text.
"""

    @staticmethod
    def get_capability_matching_template(command: str, robot_capabilities: List[str]) -> str:
        """
        Get a template for matching commands to robot capabilities.

        Args:
            command: Natural language command
            robot_capabilities: List of robot capabilities

        Returns:
            Prompt template string
        """
        capabilities_str = ", ".join(robot_capabilities)
        return f"""
Command: "{command}"

Robot Capabilities: {capabilities_str}

Determine if the robot can execute this command with its available capabilities.
If yes, identify which capabilities will be used and in what sequence.
If no, explain why and suggest alternatives if possible.

Return a JSON object with 'can_execute' (boolean), 'used_capabilities' (array), 'execution_plan' (array of steps), and 'alternatives' (array).
Return ONLY the JSON, no other text.
"""


# Global instance for easy access
prompt_templates = PromptTemplates()