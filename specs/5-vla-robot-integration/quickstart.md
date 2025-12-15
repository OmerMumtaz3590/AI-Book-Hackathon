# Quickstart Guide: Vision-Language-Action (VLA) Module

**Feature**: 5-vla-robot-integration
**Date**: 2025-12-07
**Status**: Complete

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

### 1. Install ROS 2 Humble

```bash
# Add ROS 2 repository
sudo apt update && sudo apt install -y curl gnupg lsb-release
curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key | sudo gpg --dearmor -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(source /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

# Install ROS 2 Humble
sudo apt update
sudo apt install -y ros-humble-desktop python3-rosdep2 python3-colcon-common-extensions
sudo apt install -y ros-humble-cv-bridge ros-humble-tf2-tools ros-humble-tf2-eigen

# Setup environment
source /opt/ros/humble/setup.bash
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
```

### 2. Create Python Virtual Environment

```bash
# Create and activate virtual environment
python3 -m venv vla_env
source vla_env/bin/activate

# Install required Python packages
pip install openai speech-recognition rclpy transformers torch
pip install numpy scipy pyyaml
```

### 3. Set Environment Variables

```bash
# Set your OpenAI API key
export OPENAI_API_KEY="your-openai-api-key-here"

# Source ROS 2 environment
source /opt/ros/humble/setup.bash
```

## Basic Voice Command Processing

### 1. Test Audio Input

```python
import speech_recognition as sr

def test_microphone():
    r = sr.Recognizer()
    mic = sr.Microphone()

    print("Testing microphone...")
    with mic as source:
        r.adjust_for_ambient_noise(source)
        print("Say something!")
        audio = r.listen(source)

    try:
        text = r.recognize_google(audio)
        print(f"You said: {text}")
    except sr.UnknownValueError:
        print("Could not understand audio")
    except sr.RequestError as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_microphone()
```

### 2. Basic Whisper Integration

```python
import openai
from pathlib import Path

def transcribe_with_whisper(audio_file_path):
    with open(audio_file_path, "rb") as audio_file:
        transcript = openai.Audio.transcribe("whisper-1", audio_file)
    return transcript.text

# Example usage
# transcript = transcribe_with_whisper("path/to/audio.wav")
# print(f"Transcript: {transcript}")
```

## Cognitive Planning Example

### 1. Simple LLM Planning Function

```python
import openai

def generate_action_plan(transcript):
    prompt = f"""
    Convert the following human command into a sequence of robotic actions:
    Command: "{transcript}"

    Return a JSON array of actions with these types:
    - "move_to_location": {{ "location": "name" }}
    - "detect_object": {{ "object": "name" }}
    - "grasp_object": {{ "object": "name" }}
    - "manipulate_object": {{ "action": "pick/put/place", "target": "location" }}

    Respond with only the JSON array, no additional text.
    """

    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content
```

## ROS 2 Action Execution

### 1. Basic ROS 2 Node Structure

```python
import rclpy
from rclpy.node import Node
from std_msgs.msg import String

class VLAActionExecutor(Node):
    def __init__(self):
        super().__init__('vla_action_executor')
        self.subscription = self.create_subscription(
            String,
            'vla_commands',
            self.listener_callback,
            10)
        self.publisher = self.create_publisher(String, 'vla_results', 10)

    def listener_callback(self, msg):
        self.get_logger().info(f'Received command: {msg.data}')
        # Process the command and execute actions
        result = self.execute_command(msg.data)
        self.publisher.publish(String(data=result))

    def execute_command(self, command):
        # Implement command execution logic
        return f"Executed: {command}"

def main(args=None):
    rclpy.init(args=args)
    executor = VLAActionExecutor()
    rclpy.spin(executor)
    executor.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

## Complete VLA Pipeline Example

### 1. Main VLA Integration Script

```python
#!/usr/bin/env python3

import openai
import speech_recognition as sr
import rclpy
from pathlib import Path
import json

class VLAPipeline:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

    def capture_voice_command(self):
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source)
            print("Listening for command...")
            audio = self.recognizer.listen(source)

        # Save audio for Whisper API
        audio_file = "temp_command.wav"
        with open(audio_file, "wb") as f:
            f.write(audio.get_wav_data())

        return audio_file

    def transcribe_command(self, audio_file):
        with open(audio_file, "rb") as audio:
            transcript = openai.Audio.transcribe("whisper-1", audio)
        return transcript.text

    def generate_action_plan(self, transcript):
        # Implementation from previous example
        pass

    def execute_plan(self, action_plan):
        # Execute ROS 2 actions
        pass

def main():
    # Initialize ROS 2
    rclpy.init()

    # Initialize VLA pipeline
    vla = VLAPipeline()

    # Capture and process voice command
    audio_file = vla.capture_voice_command()
    transcript = vla.transcribe_command(audio_file)
    print(f"Transcribed: {transcript}")

    # Generate and execute action plan
    action_plan = vla.generate_action_plan(transcript)
    vla.execute_plan(action_plan)

    # Cleanup
    rclpy.shutdown()

if __name__ == "__main__":
    main()
```

## Running the System

### 1. Start ROS 2 Environment

```bash
# In terminal 1: Source ROS 2 and launch robot
source /opt/ros/humble/setup.bash
cd ~/vla_project
source vla_env/bin/activate
# Launch your robot's ROS 2 nodes
```

### 2. Run VLA System

```bash
# In terminal 2: Run the VLA system
source /opt/ros/humble/setup.bash
cd ~/vla_project
source vla_env/bin/activate
python3 vla_pipeline.py
```

### 3. Issue Voice Command

Speak a command like "Pick up the red block and place it on the table" and observe the system processing the command through the full VLA pipeline.

## Troubleshooting

### Common Issues

1. **Audio Input Issues**: Ensure microphone permissions and test with `arecord -D hw:0,0 -f cd test.wav`
2. **ROS 2 Connection**: Verify ROS 2 network configuration with `ros2 topic list`
3. **API Keys**: Confirm OpenAI API key is set in environment variables
4. **Python Dependencies**: Ensure all packages are installed in the virtual environment

## Next Steps

- Implement the complete capstone project following the detailed chapters
- Extend the action vocabulary for more complex robot behaviors
- Add error handling and recovery strategies
- Implement the complete documentation set with APA citations