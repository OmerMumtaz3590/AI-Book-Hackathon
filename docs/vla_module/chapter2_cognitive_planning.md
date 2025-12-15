# Chapter 2: Cognitive Planning - LLM to ROS 2 Action Sequence

## Overview

This chapter covers the cognitive planning component of the Vision-Language-Action (VLA) system. It details how Large Language Models (LLMs) generate executable ROS 2 action sequences from natural language commands, bridging human language with robot action execution.

## Learning Objectives

By the end of this chapter, you will be able to:
1. Understand the cognitive planning architecture and LLM integration
2. Generate action sequences from natural language commands
3. Validate and optimize cognitive plans
4. Implement error handling and recovery strategies
5. Configure and tune the planning system for different robot capabilities

## Architecture

The cognitive planning system consists of four main components:

### 1. Natural Language Interface
- Receives processed text from the voice processing system
- Parses and interprets command intent
- Extracts relevant parameters and context

### 2. LLM Planning Service
- Interfaces with OpenAI's GPT models
- Converts natural language to structured action sequences
- Generates detailed execution plans

### 3. Action Validation Layer
- Validates generated action sequences
- Checks for safety and feasibility
- Provides optimization suggestions

### 4. Cognitive Plan Model
- Represents structured plans with metadata
- Tracks execution status and results
- Enables plan modification and optimization

## Implementation

### Cognitive Planning Service

The core of the cognitive planning system is the CognitivePlanningService:

```python
from src.vla.services.cognitive_planning import CognitivePlanningService

planning_service = CognitivePlanningService()
cognitive_plan = await planning_service.generate_plan(voice_command)
```

### LLM Integration

The system uses OpenAI's GPT models to generate action sequences:

```python
# The planning service automatically handles LLM integration
# It creates structured prompts for action sequence generation
plan = await planning_service.generate_plan(voice_command, robot_capabilities)
```

### Action Types

The system supports the following action types:

1. **move_to**: Navigate to a specific location
2. **detect_object**: Identify and locate objects
3. **grasp_object**: Pick up an object
4. **manipulate_object**: Perform operations on objects
5. **release_object**: Release a grasped object
6. **rotate**: Rotate the robot or a part of it
7. **speak**: Output speech to the user
8. **stop**: Halt current operations
9. **wait**: Pause for a specified duration

### Plan Validation

Each generated plan undergoes comprehensive validation:

```python
validation_result = await planning_service.validate_plan(cognitive_plan)
if not validation_result['is_valid']:
    print("Plan validation issues:", validation_result['issues'])
    print("Suggestions:", validation_result['suggestions'])
```

## API Usage

### Generating Cognitive Plans

The system provides a REST API endpoint for plan generation:

```
POST /planning/generate
Content-Type: application/json

{
  "voice_command_id": "uuid-string",
  "transcription": "Pick up the red block and place it on the table",
  "robot_capabilities": ["arm_manipulation", "mobile_base", "camera_vision"]
}
```

Example request using curl:
```bash
curl -X POST "http://localhost:8000/planning/generate" \
  -H "Content-Type: application/json" \
  -H "accept: application/json" \
  -d '{
    "voice_command_id": "123e4567-e89b-12d3-a456-426614174000",
    "transcription": "Pick up the red block and place it on the table",
    "robot_capabilities": ["arm_manipulation", "mobile_base", "camera_vision"]
  }'
```

### Response Format

```json
{
  "id": "uuid-string",
  "voice_command_id": "123e4567-e89b-12d3-a456-426614174000",
  "plan_description": "Pick up the red block and place it on the table",
  "action_sequence": [
    {
      "id": "uuid",
      "cognitive_plan_id": "uuid",
      "action_type": "detect_object",
      "parameters": {
        "object_type": "red block",
        "color": "red",
        "shape": "block"
      },
      "execution_order": 0,
      "timeout": 10.0,
      "status": "pending",
      "error_message": null,
      "timestamp": "2025-12-07T10:30:00.123456"
    }
  ],
  "timestamp": "2025-12-07T10:30:00.123456",
  "status": "approved",
  "execution_log": null
}
```

### Plan Validation

Validate a plan before execution:

```
POST /planning/validate
Content-Type: application/json

{
  "plan_id": "uuid-string",
  "action_sequence": [...]
}
```

## Configuration

The cognitive planning system is configured through environment variables:

```bash
# OpenAI API configuration
OPENAI_API_KEY=your-api-key-here
LLM_MODEL=gpt-3.5-turbo  # or gpt-4 for more complex planning

# Performance settings
LLM_TIMEOUT_SECONDS=10.0  # Maximum time to wait for LLM response

# Planning constraints
MAX_PLAN_ACTIONS=50       # Maximum number of actions in a plan
DEFAULT_ACTION_TIMEOUT=30.0  # Default timeout for actions
```

## Error Handling

The system handles various error scenarios:

- **LLM API Errors**: Returns 422 status with specific error codes
- **Invalid Commands**: Returns detailed validation issues
- **Capability Mismatches**: Suggests alternative approaches
- **Plan Validation Failures**: Provides detailed feedback

## Quality Standards

To achieve the 90% successful plan creation rate:
- Use clear, specific commands
- Specify object attributes when relevant
- Consider robot capabilities in commands
- Structure commands with clear goals

## Testing

### Unit Tests

The system includes unit tests for core functionality:

```bash
python -m pytest tests/unit/test_cognitive_planning.py
```

### Integration Tests

API integration tests verify end-to-end functionality:

```bash
python -m pytest tests/integration/test_planning_api.py
```

## Best Practices

1. **Command Clarity**: Use specific, unambiguous language
2. **Object Identification**: Include color, size, or other distinguishing features
3. **Sequential Actions**: Break complex tasks into simpler steps
4. **Error Recovery**: Design commands that can be recovered from failures
5. **Safety First**: Include safety checks in complex action sequences

## Advanced Topics

### Prompt Engineering

The system uses sophisticated prompt templates to guide LLM behavior:

```python
from src.vla.llm.prompt_templates import prompt_templates

template = prompt_templates.get_action_planning_template()
```

### Plan Optimization

The system can optimize plans for efficiency:

```python
optimized_plan = await planning_service.optimize_plan(cognitive_plan)
```

### Safety Validation

Plans can be validated for safety considerations:

```python
safety_result = await planning_service.validate_safety(cognitive_plan)
```

## References

1. OpenAI API Documentation: https://platform.openai.com/docs/api-reference/chat
2. ROS 2 Action Architecture: https://docs.ros.org/en/rolling/Concepts/About-Actions.html
3. Natural Language Processing for Robotics
4. Cognitive Architectures for Robot Planning

---

This chapter bridges the gap between natural language understanding and robot action execution. The next chapter covers the complete end-to-end system and capstone project implementation.