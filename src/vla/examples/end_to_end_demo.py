#!/usr/bin/env python3
"""
Complete VLA System End-to-End Demo

This script demonstrates the complete Vision-Language-Action pipeline:
1. Voice command processing through Whisper
2. Cognitive planning with LLM
3. Action execution on a humanoid robot

The demo can run in different modes:
- Audio file mode: Process a pre-recorded audio file
- Text mode: Process a text command directly (for testing without audio)
- Interactive mode: Record audio from microphone and process it
"""

import asyncio
import argparse
import sys
import os
from pathlib import Path
import logging

# Add the project root to the Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.vla.core.vla_pipeline import VLAPipeline
from src.vla.voice.audio_processing import audio_processor
from src.vla.utils.logging import setup_logging
from src.vla.config import VLAConfig


async def run_audio_file_demo(audio_file_path: str, robot_name: str = "demo_robot"):
    """
    Run the VLA pipeline with a pre-recorded audio file.

    Args:
        audio_file_path: Path to the audio file to process
        robot_name: Name of the robot to use for simulation
    """
    print(f"🚀 Starting VLA End-to-End Demo")
    print(f"Audio file: {audio_file_path}")
    print(f"Robot: {robot_name}")
    print("-" * 50)

    # Initialize the pipeline
    pipeline = VLAPipeline(robot_name=robot_name)

    try:
        # Initialize the pipeline
        success = await pipeline.initialize()
        if not success:
            print("❌ Failed to initialize VLA pipeline")
            return False

        print("✅ Pipeline initialized successfully")

        # Execute the end-to-end workflow
        print(f"🎤 Processing audio file: {audio_file_path}")
        result = await pipeline.execute_end_to_end(
            audio_file_path=audio_file_path,
            robot_capabilities=["arm_manipulation", "mobile_base", "camera_vision"]
        )

        # Display results
        print("\n📊 Execution Results:")
        print(f"  Success: {result['success']}")
        print(f"  Total Time: {result['total_time']:.2f}s")
        print(f"  Timestamp: {result['timestamp']}")

        if result['success']:
            voice_cmd = result['voice_command']
            print(f"\n💬 Transcription: {voice_cmd['transcription']}")
            print(f"  Confidence: {voice_cmd['confidence']:.2f}")
            print(f"  Status: {voice_cmd['status']}")

            plan = result['cognitive_plan']
            print(f"\n🧠 Planning:")
            print(f"  Description: {plan['plan_description']}")
            print(f"  Actions: {len(plan['action_sequence'])}")

            exec_result = result['execution_result']
            print(f"\n🤖 Execution:")
            print(f"  Success: {exec_result['success']}")
            print(f"  Completed: {exec_result['completed_actions']}/{exec_result['total_actions']}")
            print(f"  Log: {exec_result['execution_log']}")

            print("\n🎉 Demo completed successfully!")
        else:
            print(f"\n❌ Demo failed: {result['error_message']}")
            return False

    except Exception as e:
        print(f"\n💥 Demo error: {str(e)}")
        return False

    finally:
        await pipeline.shutdown()

    return True


async def run_text_demo(command_text: str, robot_name: str = "demo_robot"):
    """
    Run the VLA pipeline with a text command (bypassing voice processing).

    Args:
        command_text: Natural language command as text
        robot_name: Name of the robot to use for simulation
    """
    print(f"🚀 Starting VLA Text Demo")
    print(f"Command: '{command_text}'")
    print(f"Robot: {robot_name}")
    print("-" * 50)

    # Initialize the pipeline
    pipeline = VLAPipeline(robot_name=robot_name)

    try:
        # Initialize the pipeline
        success = await pipeline.initialize()
        if not success:
            print("❌ Failed to initialize VLA pipeline")
            return False

        print("✅ Pipeline initialized successfully")

        # Execute the command text workflow
        print(f"🧠 Processing command: {command_text}")
        result = await pipeline.execute_command_text(
            command_text=command_text,
            robot_capabilities=["arm_manipulation", "mobile_base", "camera_vision"]
        )

        # Display results
        print("\n📊 Execution Results:")
        print(f"  Success: {result['success']}")
        print(f"  Total Time: {result['total_time']:.2f}s")
        print(f"  Timestamp: {result['timestamp']}")

        if result['success']:
            voice_cmd = result['voice_command']
            print(f"\n💬 Command: {voice_cmd['transcription']}")

            plan = result['cognitive_plan']
            print(f"\n🧠 Planning:")
            print(f"  Description: {plan['plan_description']}")
            print(f"  Actions: {len(plan['action_sequence'])}")

            exec_result = result['execution_result']
            print(f"\n🤖 Execution:")
            print(f"  Success: {exec_result['success']}")
            print(f"  Completed: {exec_result['completed_actions']}/{exec_result['total_actions']}")
            print(f"  Log: {exec_result['execution_log']}")

            print("\n🎉 Text demo completed successfully!")
        else:
            print(f"\n❌ Demo failed: {result['error_message']}")
            return False

    except Exception as e:
        print(f"\n💥 Demo error: {str(e)}")
        return False

    finally:
        await pipeline.shutdown()

    return True


async def run_interactive_demo(robot_name: str = "demo_robot"):
    """
    Run the VLA pipeline with interactive audio recording.

    Args:
        robot_name: Name of the robot to use for simulation
    """
    print(f"🚀 Starting VLA Interactive Demo")
    print(f"Robot: {robot_name}")
    print("Please speak your command when prompted...")
    print("-" * 50)

    # Initialize the pipeline
    pipeline = VLAPipeline(robot_name=robot_name)

    try:
        # Initialize the pipeline
        success = await pipeline.initialize()
        if not success:
            print("❌ Failed to initialize VLA pipeline")
            return False

        print("✅ Pipeline initialized successfully")

        # Record audio from microphone
        print("\n🎤 Recording audio for 5 seconds...")
        audio_file = audio_processor.record_audio(duration=5.0)
        print(f"✅ Audio recorded: {audio_file}")

        # Execute the end-to-end workflow
        print(f"\n🧠 Processing recorded audio...")
        result = await pipeline.execute_end_to_end(
            audio_file_path=audio_file,
            robot_capabilities=["arm_manipulation", "mobile_base", "camera_vision"]
        )

        # Display results
        print("\n📊 Execution Results:")
        print(f"  Success: {result['success']}")
        print(f"  Total Time: {result['total_time']:.2f}s")
        print(f"  Timestamp: {result['timestamp']}")

        if result['success']:
            voice_cmd = result['voice_command']
            print(f"\n💬 Transcription: {voice_cmd['transcription']}")
            print(f"  Confidence: {voice_cmd['confidence']:.2f}")
            print(f"  Status: {voice_cmd['status']}")

            plan = result['cognitive_plan']
            print(f"\n🧠 Planning:")
            print(f"  Description: {plan['plan_description']}")
            print(f"  Actions: {len(plan['action_sequence'])}")

            exec_result = result['execution_result']
            print(f"\n🤖 Execution:")
            print(f"  Success: {exec_result['success']}")
            print(f"  Completed: {exec_result['completed_actions']}/{exec_result['total_actions']}")
            print(f"  Log: {exec_result['execution_log']}")

            print("\n🎉 Interactive demo completed successfully!")
        else:
            print(f"\n❌ Demo failed: {result['error_message']}")
            return False

    except Exception as e:
        print(f"\n💥 Demo error: {str(e)}")
        return False

    finally:
        await pipeline.shutdown()

    return True


async def run_system_health_check():
    """Run a system health check to verify all components are working."""
    print("🏥 Running VLA System Health Check...")
    print("-" * 50)

    pipeline = VLAPipeline()

    try:
        # Initialize the pipeline
        success = await pipeline.initialize()
        if not success:
            print("❌ Pipeline initialization failed")
            return False

        print("✅ Pipeline initialized")

        # Get system health
        health = await pipeline.get_system_health()
        print(f"📊 System Health:")
        print(f"  Status: {health['status']}")
        print(f"  Timestamp: {health['timestamp']}")

        if 'services' in health:
            print("  Services:")
            for service, status in health['services'].items():
                status_str = "✅" if status['status'] == 'available' else "❌"
                print(f"    {status_str} {service}: {status['status']}")

        # Get pipeline status
        status = await pipeline.get_pipeline_status()
        print(f"\n🚦 Pipeline Status:")
        print(f"  Status: {status['pipeline_status']}")
        print(f"  Initialized: {status['is_initialized']}")
        print(f"  Last Execution: {status['last_execution_time']}")

        print("\n✅ System health check completed")

    except Exception as e:
        print(f"\n💥 Health check error: {str(e)}")
        return False

    finally:
        await pipeline.shutdown()

    return True


def main():
    """Main function to run the VLA demo."""
    parser = argparse.ArgumentParser(description="VLA System End-to-End Demo")
    parser.add_argument(
        "mode",
        choices=["audio", "text", "interactive", "health"],
        help="Demo mode: 'audio' for file, 'text' for direct command, 'interactive' for recording, 'health' for system check"
    )
    parser.add_argument(
        "--audio-file",
        type=str,
        help="Path to audio file (required for 'audio' mode)"
    )
    parser.add_argument(
        "--command",
        type=str,
        help="Text command (required for 'text' mode)"
    )
    parser.add_argument(
        "--robot",
        type=str,
        default="demo_robot",
        help="Robot name for simulation (default: demo_robot)"
    )

    args = parser.parse_args()

    # Setup logging
    logger = setup_logging("VLA_Demo")
    logger.setLevel(logging.INFO)

    # Validate arguments
    if args.mode == "audio" and not args.audio_file:
        print("❌ Audio mode requires --audio-file argument")
        parser.print_help()
        return 1

    if args.mode == "text" and not args.command:
        print("❌ Text mode requires --command argument")
        parser.print_help()
        return 1

    # Validate file exists for audio mode
    if args.mode == "audio":
        if not os.path.exists(args.audio_file):
            print(f"❌ Audio file does not exist: {args.audio_file}")
            return 1

    # Check configuration
    config = VLAConfig()
    if not config.validate_config():
        print("⚠️  Configuration validation warnings - some features may not work")
        print("   Ensure OPENAI_API_KEY is set in environment variables")

    # Run the appropriate demo mode
    try:
        if args.mode == "audio":
            success = asyncio.run(run_audio_file_demo(args.audio_file, args.robot))
        elif args.mode == "text":
            success = asyncio.run(run_text_demo(args.command, args.robot))
        elif args.mode == "interactive":
            success = asyncio.run(run_interactive_demo(args.robot))
        elif args.mode == "health":
            success = asyncio.run(run_system_health_check())
        else:
            print(f"❌ Unknown mode: {args.mode}")
            return 1

        return 0 if success else 1

    except KeyboardInterrupt:
        print("\n⚠️  Demo interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Demo failed with exception: {str(e)}")
        return 1


if __name__ == "__main__":
    exit(main())