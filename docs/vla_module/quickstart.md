# Quickstart Guide: Vision-Language-Action (VLA) Module

## Overview

This guide provides a step-by-step introduction to implementing the Vision-Language-Action (VLA) system that integrates voice commands, cognitive planning, and robot execution. The system processes voice input through OpenAI Whisper, generates action plans with an LLM, and executes those plans on a humanoid robot using ROS 2.

## Prerequisites

- Ubuntu 22.04 LTS (recommended for ROS 2 Humble compatibility)
- Python 3.10 or higher
- ROS 2 Humble Hawksbill installed
- OpenAI API key
- Microphone for voice input (for physical implementation)
- Humanoid robot (physical or simulated) with ROS 2 support

## Setup Environment

### 1. Install Dependencies

```bash
# Clone the VLA project
git clone https://github.com/your-org/vla-project.git
cd vla-project

# Create and activate virtual environment
python3 -m venv vla_env
source vla_env/bin/activate

# Install required Python packages
pip install -r requirements.txt
```

### 2. Set Environment Variables

```bash
# Set your OpenAI API key
export OPENAI_API_KEY="your-openai-api-key-here"

# Source ROS 2 environment (if using ROS 2)
source /opt/ros/humble/setup.bash
```

## Basic Usage

### 1. Initialize the VLA Pipeline

```python
from src.vla.core.vla_pipeline import VLAPipeline

# Initialize the complete pipeline
vla_pipeline = VLAPipeline(robot_name="humanoid_robot", robot_namespace="/robot")

# Initialize the pipeline (connects to services)
await vla_pipeline.initialize()
```

### 2. Process Voice Command

```python
# Execute complete end-to-end workflow
result = await vla_pipeline.execute_end_to_end(
    audio_file_path="command.wav",
    language="en",
    robot_capabilities=["arm_manipulation", "mobile_base", "camera_vision"]
)

print(f"Execution success: {result['success']}")
print(f"Transcription: {result['voice_command']['transcription']}")
print(f"Completed actions: {result['execution_result']['completed_actions']}")
```

### 3. Use Individual Components

#### Voice Processing
```python
from src.vla.services.whisper_service import WhisperService

whisper_service = WhisperService()
voice_command = await whisper_service.process_audio_file("command.wav")
print(f"Transcription: {voice_command.transcription}")
```

#### Cognitive Planning
```python
from src.vla.services.cognitive_planning import CognitivePlanningService

planning_service = CognitivePlanningService()
cognitive_plan = await planning_service.generate_plan(voice_command)
print(f"Generated {len(cognitive_plan.action_sequence)} actions")
```

#### Action Execution
```python
from src.vla.ros2.action_sequencer import ActionSequencer

sequencer = ActionSequencer()
execution_result = await sequencer.execute_plan(cognitive_plan)
print(f"Execution success: {execution_result.success}")
```

## Using the Demo Script

The VLA system includes a comprehensive demo script:

```bash
# Run with audio file
python src/vla/examples/end_to_end_demo.py audio --audio-file command.wav --robot demo_robot

# Run with text command (for testing without audio)
python src/vla/examples/end_to_end_demo.py text --command "Pick up the red block" --robot demo_robot

# Run system health check
python src/vla/examples/end_to_end_demo.py health
```

## API Usage

The VLA system provides REST API endpoints:

### Voice Processing API
```
POST /voice/process
Content-Type: multipart/form-data

- audio: audio file (required)
- language: language code (optional, e.g., "en", "es")
```

### Planning API
```
POST /planning/generate
Content-Type: application/json

{
  "voice_command_id": "uuid",
  "transcription": "Natural language command",
  "robot_capabilities": ["arm_manipulation", "mobile_base"]
}
```

### Action Execution API
```
POST /actions/execute
Content-Type: application/json

{
  "plan_id": "uuid",
  "action_sequence": [...],
  "robot_id": "robot-01"
}
```

## Running the System

### 1. Start the VLA Service

```bash
# Activate environment
source vla_env/bin/activate
source /opt/ros/humble/setup.bash  # If using ROS 2

# Run the VLA system
python -m src.vla.core.vla_pipeline
```

### 2. Issue Voice Commands

Use the demo script or API to process voice commands:

```bash
# Process a voice command
python src/vla/examples/end_to_end_demo.py audio --audio-file my_command.wav
```

## Configuration

The system is configured via environment variables:

```bash
# OpenAI API configuration
OPENAI_API_KEY=your-api-key-here
OPENAI_API_BASE=https://api.openai.com/v1  # Optional custom endpoint
OPENAI_ORGANIZATION=org-your-org-id        # Optional organization ID

# Performance settings
WHISPER_TRANSCRIPTION_THRESHOLD=0.85  # Minimum confidence for valid transcription
LLM_TIMEOUT_SECONDS=10.0              # Timeout for LLM calls

# File paths
AUDIO_INPUT_DIR=./audio_input
AUDIO_OUTPUT_DIR=./audio_output
TEMP_DIR=./temp

# Robot configuration
DEFAULT_ROBOT_NAME=humanoid_robot
ROBOT_IP=127.0.0.1
ROBOT_PORT=8080

# Logging
LOG_LEVEL=INFO
LOG_FILE=vla_system.log
```

## Troubleshooting

### Common Issues

1. **API Key Issues**: Verify `OPENAI_API_KEY` is set and has proper permissions
2. **Audio Format Issues**: Ensure audio files are in supported formats (WAV, MP3, MP4, M4A, MPGA, MPEG, WebM)
3. **ROS 2 Connection**: Check ROS 2 network configuration and ensure robot nodes are running
4. **Rate Limits**: OpenAI API may have rate limits; implement appropriate throttling

### System Health Check

Run the health check to verify all components:

```bash
python src/vla/examples/end_to_end_demo.py health
```

## Next Steps

- Review the complete documentation in the `/docs/vla_module/` directory
- Implement custom action handlers for specific robot capabilities
- Extend the prompt templates in `/src/vla/llm/prompt_templates.py` for specialized tasks
- Add custom validation and error handling for your specific use cases
- Explore the API endpoints for integration with other systems