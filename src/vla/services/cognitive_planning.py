"""
Cognitive planning service for VLA system.

This module provides LLM-based cognitive planning to generate ROS 2 action sequences from natural language commands.
"""
import asyncio
import json
from typing import Dict, Any, List, Optional
import openai
import logging
from .base_service import BaseService
from ..models.voice_command import VoiceCommand, VoiceCommandStatus
from ..models.cognitive_plan import CognitivePlan, CognitivePlanStatus
from ..models.ros2_action import ROS2Action, ROS2ActionStatus
from ..utils.errors import PlanningError
from ..utils.logging import get_logger
from ..config import VLAConfig
from ..utils.cache import planning_cache


class CognitivePlanningService(BaseService):
    """Service for generating cognitive plans from natural language commands."""

    def __init__(self):
        super().__init__()
        self.logger = get_logger("CognitivePlanningService")

        # Initialize OpenAI client for LLM calls
        if not self.config.OPENAI_API_KEY:
            raise PlanningError("OpenAI API key is not configured")

        openai.api_key = self.config.OPENAI_API_KEY

        if self.config.OPENAI_API_BASE:
            openai.base_url = self.config.OPENAI_API_BASE

        if self.config.OPENAI_ORGANIZATION:
            openai.organization = self.config.OPENAI_ORGANIZATION

        # Default LLM model for planning
        self.llm_model = "gpt-3.5-turbo"  # Can be overridden via config

    async def generate_plan(self, voice_command: VoiceCommand,
                          robot_capabilities: Optional[List[str]] = None) -> CognitivePlan:
        """
        Generate a cognitive plan from a voice command.

        Args:
            voice_command: The voice command to generate a plan for
            robot_capabilities: List of robot capabilities to consider

        Returns:
            CognitivePlan object with action sequence
        """
        try:
            self.logger.info(f"Generating cognitive plan for command: {voice_command.transcription}")

            # Log API key presence without exposing the key itself
            api_key_status = "SET" if self.config.OPENAI_API_KEY else "NOT SET"
            self.logger.debug(f"OpenAI API key status: {api_key_status}")

            # Validate the voice command
            if voice_command.status != VoiceCommandStatus.PROCESSED:
                raise PlanningError(f"Voice command {voice_command.id} is not processed successfully")

            if not voice_command.transcription.strip():
                raise PlanningError(f"Voice command {voice_command.id} has empty transcription")

            # Check cache first
            cached_plan = await planning_cache.get_cached_plan(voice_command.transcription, robot_capabilities)
            if cached_plan:
                self.logger.info(f"Using cached plan for command: {voice_command.transcription[:50]}...")

                # Create CognitivePlan from cached data
                action_sequence = []
                for action_data in cached_plan.get('action_sequence', []):
                    action = ROS2Action(
                        id=action_data.get('id', ''),
                        cognitive_plan_id="",  # Will be set when plan is saved
                        action_type=action_data.get('action_type', 'unknown'),
                        parameters=action_data.get('parameters', {}),
                        execution_order=action_data.get('execution_order', 0),
                        timeout=action_data.get('timeout', 10.0),
                        status=ROS2ActionStatus.PENDING
                    )
                    action_sequence.append(action)

                cognitive_plan = CognitivePlan(
                    id="",
                    voice_command_id=voice_command.id,
                    plan_description=cached_plan.get('plan_description', 'Cached plan'),
                    action_sequence=action_sequence
                )
                cognitive_plan.status = CognitivePlanStatus.APPROVED
                return cognitive_plan

            # Generate the plan using LLM
            plan_description, action_sequence = await self._generate_action_sequence(
                voice_command.transcription,
                robot_capabilities or []
            )

            # Create CognitivePlan object
            cognitive_plan = CognitivePlan(
                id="",
                voice_command_id=voice_command.id,
                plan_description=plan_description,
                action_sequence=action_sequence
            )

            cognitive_plan.status = CognitivePlanStatus.APPROVED  # Default to approved

            # Cache the result for future use
            cache_data = {
                'plan_description': plan_description,
                'action_sequence': [action.to_dict() for action in action_sequence]
            }
            await planning_cache.cache_plan(voice_command.transcription, robot_capabilities, cache_data)

            self.logger.info(f"Successfully generated cognitive plan with {len(action_sequence)} actions")

            return cognitive_plan

        except Exception as e:
            self.logger.error(f"Error generating cognitive plan: {str(e)}")
            error_plan = CognitivePlan(
                id="",
                voice_command_id=voice_command.id,
                plan_description="Plan generation failed",
                action_sequence=[],
                status=CognitivePlanStatus.REJECTED,
                execution_log=str(e)
            )
            return error_plan

    async def _generate_action_sequence(self, command: str,
                                      robot_capabilities: List[str]) -> tuple[str, List[ROS2Action]]:
        """
        Internal method to generate action sequence using LLM.

        Args:
            command: Natural language command
            robot_capabilities: List of robot capabilities

        Returns:
            Tuple of (plan description, action sequence)
        """
        try:
            # Create a detailed prompt for the LLM
            prompt = self._create_planning_prompt(command, robot_capabilities)

            # Call the LLM
            response = await openai.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that converts natural language commands into sequences of robot actions. Respond with a JSON object containing 'plan_description' and 'actions' array. Each action should have 'action_type', 'parameters', and 'execution_order'. Use only the action types: 'move_to', 'detect_object', 'grasp_object', 'manipulate_object', 'release_object', 'rotate', 'speak', 'stop', 'wait'. Return ONLY the JSON, no other text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,  # Lower temperature for more consistent outputs
                timeout=self.config.LLM_TIMEOUT_SECONDS
            )

            # Extract the response
            response_text = response.choices[0].message.content.strip()

            # Clean the response to extract JSON if there's extra text
            if response_text.startswith("```json"):
                response_text = response_text[7:]  # Remove ```json
            if response_text.endswith("```"):
                response_text = response_text[:-3]  # Remove ```

            response_text = response_text.strip()

            # Parse the JSON response
            try:
                result = json.loads(response_text)
            except json.JSONDecodeError as e:
                self.logger.error(f"Failed to parse LLM response as JSON: {e}")
                self.logger.debug(f"LLM response: {response_text}")
                raise PlanningError(f"LLM returned invalid JSON: {str(e)}")

            plan_description = result.get('plan_description', 'Generated plan')
            raw_actions = result.get('actions', [])

            # Convert raw actions to ROS2Action objects
            actions = []
            for idx, raw_action in enumerate(raw_actions):
                action = ROS2Action(
                    id="",
                    cognitive_plan_id="",  # Will be set when plan is saved
                    action_type=raw_action.get('action_type', 'unknown'),
                    parameters=raw_action.get('parameters', {}),
                    execution_order=raw_action.get('execution_order', idx),
                    timeout=raw_action.get('timeout', 10.0),  # Default 10 second timeout
                    status=ROS2ActionStatus.PENDING
                )
                actions.append(action)

            # Sort actions by execution order
            actions.sort(key=lambda x: x.execution_order)

            self.logger.debug(f"Generated {len(actions)} actions for command: {command}")
            return plan_description, actions

        except Exception as e:
            self.logger.error(f"Error in LLM planning: {str(e)}")
            raise PlanningError(f"Failed to generate action sequence: {str(e)}")

    def _create_planning_prompt(self, command: str, robot_capabilities: List[str]) -> str:
        """
        Create a detailed prompt for the LLM to generate action sequences.

        Args:
            command: Natural language command
            robot_capabilities: List of robot capabilities

        Returns:
            Formatted prompt string
        """
        capabilities_str = ", ".join(robot_capabilities) if robot_capabilities else "standard humanoid robot capabilities"

        prompt = f"""
Command: "{command}"

Robot Capabilities: {capabilities_str}

Convert this command into a sequence of robot actions. Consider the following constraints:
- Use only these action types: 'move_to', 'detect_object', 'grasp_object', 'manipulate_object', 'release_object', 'rotate', 'speak', 'stop', 'wait'
- Each action should have parameters appropriate to its type
- Assign execution_order to indicate the sequence (starting from 0)
- Include reasonable timeouts for each action (typically 5-30 seconds)

Return a JSON object with:
- 'plan_description': A brief description of the plan
- 'actions': Array of action objects, each with 'action_type', 'parameters', 'execution_order', and 'timeout'

Example structure:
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
    }}
  ]
}}
"""
        return prompt

    async def validate_plan(self, plan: CognitivePlan) -> Dict[str, Any]:
        """
        Validate a cognitive plan before execution.

        Args:
            plan: The cognitive plan to validate

        Returns:
            Dictionary with validation results
        """
        validation_result = {
            'is_valid': True,
            'issues': [],
            'suggestions': []
        }

        try:
            # Check if plan has at least one action
            if len(plan.action_sequence) == 0:
                validation_result['is_valid'] = False
                validation_result['issues'].append('Plan has no actions')
                validation_result['suggestions'].append('Add at least one action to the plan')

            # Check if all actions are valid
            for i, action in enumerate(plan.action_sequence):
                if not action.is_valid():
                    validation_result['is_valid'] = False
                    validation_result['issues'].append(f'Action {i} is invalid: {action.action_type}')
                    validation_result['suggestions'].append(f'Fix parameters for action {action.action_type}')

                # Check for valid action types
                valid_action_types = {
                    'move_to', 'detect_object', 'grasp_object',
                    'manipulate_object', 'release_object', 'rotate',
                    'speak', 'stop', 'wait'
                }
                if action.action_type not in valid_action_types:
                    validation_result['issues'].append(f'Action {i} has invalid type: {action.action_type}')
                    validation_result['suggestions'].append(f'Use one of the valid action types: {", ".join(valid_action_types)}')

                # Check for reasonable timeout values
                if action.timeout <= 0:
                    validation_result['issues'].append(f'Action {i} has invalid timeout: {action.timeout}')
                    validation_result['suggestions'].append(f'Set a positive timeout value for action {action.action_type}')

                # Validate action-specific parameters
                await self._validate_action_parameters(action, validation_result, i)

            # Check execution order consistency
            execution_orders = [action.execution_order for action in plan.action_sequence]
            if execution_orders != sorted(execution_orders):
                validation_result['issues'].append('Action execution order is not properly sequenced')
                validation_result['suggestions'].append('Ensure actions are ordered sequentially by execution_order')

            # Check for duplicate execution orders
            if len(execution_orders) != len(set(execution_orders)):
                validation_result['issues'].append('Duplicate execution orders found')
                validation_result['suggestions'].append('Ensure each action has a unique execution order')

            # Check for gaps in execution order sequence (should be 0, 1, 2, ... without gaps)
            sorted_orders = sorted(execution_orders)
            expected_sequence = list(range(len(sorted_orders)))
            if sorted_orders != expected_sequence:
                validation_result['issues'].append(f'Execution order has gaps: expected {expected_sequence}, got {sorted_orders}')
                validation_result['suggestions'].append('Use sequential execution orders starting from 0')

            self.logger.debug(f"Plan validation result: {validation_result['is_valid']}")
            return validation_result

        except Exception as e:
            self.logger.error(f"Error validating plan: {str(e)}")
            validation_result['is_valid'] = False
            validation_result['issues'].append(f'Validation error: {str(e)}')
            return validation_result

    async def _validate_action_parameters(self, action: 'ROS2Action', validation_result: Dict[str, Any], action_index: int):
        """
        Validate action-specific parameters.

        Args:
            action: The action to validate
            validation_result: The validation result dictionary to update
            action_index: Index of the action for error reporting
        """
        action_type = action.action_type
        params = action.parameters

        # Validate move_to action parameters
        if action_type == 'move_to':
            if 'target_location' not in params:
                validation_result['issues'].append(f'Action {action_index} (move_to) missing required parameter: target_location')
                validation_result['suggestions'].append('Add target_location parameter to move_to action')

        # Validate detect_object action parameters
        elif action_type == 'detect_object':
            required_params = ['object_type']
            missing_params = [param for param in required_params if param not in params]
            if missing_params:
                validation_result['issues'].append(f'Action {action_index} (detect_object) missing required parameters: {missing_params}')
                validation_result['suggestions'].append(f'Add required parameters {missing_params} to detect_object action')

        # Validate grasp_object action parameters
        elif action_type == 'grasp_object':
            required_params = ['object_id']
            missing_params = [param for param in required_params if param not in params]
            if missing_params:
                validation_result['issues'].append(f'Action {action_index} (grasp_object) missing required parameters: {missing_params}')
                validation_result['suggestions'].append(f'Add required parameters {missing_params} to grasp_object action')

        # Validate manipulate_object action parameters
        elif action_type == 'manipulate_object':
            required_params = ['action', 'object_id']
            missing_params = [param for param in required_params if param not in params]
            if missing_params:
                validation_result['issues'].append(f'Action {action_index} (manipulate_object) missing required parameters: {missing_params}')
                validation_result['suggestions'].append(f'Add required parameters {missing_params} to manipulate_object action')

        # Validate release_object action parameters
        elif action_type == 'release_object':
            required_params = ['object_id']
            missing_params = [param for param in required_params if param not in params]
            if missing_params:
                validation_result['issues'].append(f'Action {action_index} (release_object) missing required parameters: {missing_params}')
                validation_result['suggestions'].append(f'Add required parameters {missing_params} to release_object action')

        # Validate rotate action parameters
        elif action_type == 'rotate':
            if 'angle' not in params and 'direction' not in params:
                validation_result['issues'].append(f'Action {action_index} (rotate) missing required parameter: angle or direction')
                validation_result['suggestions'].append('Add angle (in degrees) or direction (left/right) parameter to rotate action')

        # Validate speak action parameters
        elif action_type == 'speak':
            if 'text' not in params:
                validation_result['issues'].append(f'Action {action_index} (speak) missing required parameter: text')
                validation_result['suggestions'].append('Add text parameter to speak action')

        # Validate wait action parameters
        elif action_type == 'wait':
            if 'duration' not in params:
                validation_result['issues'].append(f'Action {action_index} (wait) missing required parameter: duration')
                validation_result['suggestions'].append('Add duration (in seconds) parameter to wait action')

    async def optimize_plan(self, plan: CognitivePlan) -> CognitivePlan:
        """
        Optimize a cognitive plan by removing redundant actions or improving efficiency.

        Args:
            plan: The cognitive plan to optimize

        Returns:
            Optimized cognitive plan
        """
        try:
            # For now, just return the plan as is
            # In a more advanced implementation, this could:
            # - Remove redundant move_to actions to the same location
            # - Combine similar actions
            # - Optimize action sequence for efficiency
            self.logger.info(f"Optimized plan with {len(plan.action_sequence)} actions")
            return plan
        except Exception as e:
            self.logger.warning(f"Plan optimization failed: {str(e)}, returning original plan")
            return plan

    async def explain_plan(self, plan: CognitivePlan) -> str:
        """
        Generate a human-readable explanation of the cognitive plan.

        Args:
            plan: The cognitive plan to explain

        Returns:
            Human-readable explanation of the plan
        """
        try:
            actions_desc = []
            for action in sorted(plan.action_sequence, key=lambda x: x.execution_order):
                param_str = ", ".join([f"{k}={v}" for k, v in action.parameters.items()])
                actions_desc.append(f"{action.execution_order + 1}. {action.action_type}({param_str})")

            explanation = f"""
Plan: {plan.plan_description}
Actions ({len(plan.action_sequence)} total):
{chr(10).join(actions_desc)}

This plan will execute the following sequence of actions to fulfill the command.
            """.strip()

            return explanation
        except Exception as e:
            self.logger.error(f"Error explaining plan: {str(e)}")
            return f"Plan explanation failed: {str(e)}"