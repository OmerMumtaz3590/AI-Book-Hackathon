"""
Test client for VLA MCP Server

This script tests the connection to the VLA MCP server by sending sample requests.
"""

import asyncio
import json
import websockets
from typing import Dict, Any


async def test_mcp_connection(host: str = "localhost", port: int = 8080):
    """Test connection to the MCP server."""
    uri = f"ws://{host}:{port}"

    print(f"Connecting to MCP server at {uri}...")

    try:
        async with websockets.connect(uri) as websocket:
            print("✅ Connected to MCP server successfully!")

            # Test 1: Initialize connection
            print("\n1. Testing initialization...")
            init_request = {
                "method": "mcp/initialize",
                "params": {},
                "id": "init_1"
            }

            await websocket.send(json.dumps(init_request))
            response = await websocket.recv()
            print(f"   Response: {response}")

            # Test 2: Get capabilities
            print("\n2. Testing capabilities listing...")
            caps_request = {
                "method": "mcp/capabilities/list",
                "params": {},
                "id": "caps_1"
            }

            await websocket.send(json.dumps(caps_request))
            response = await websocket.recv()
            print(f"   Response: {response}")

            # Test 3: Test VLA-specific functionality
            print("\n3. Testing VLA capabilities...")
            vla_caps_request = {
                "method": "vla/get_capabilities",
                "params": {},
                "id": "vla_caps_1"
            }

            await websocket.send(json.dumps(vla_caps_request))
            response = await websocket.recv()
            print(f"   Response: {response}")

            # Test 4: Generate a simple plan
            print("\n4. Testing plan generation...")
            plan_request = {
                "method": "vla/generate_plan",
                "params": {
                    "transcription": "Move the red block to the left",
                    "robot_capabilities": ["arm_manipulation", "mobile_base"]
                },
                "id": "plan_1"
            }

            await websocket.send(json.dumps(plan_request))
            response = await websocket.recv()
            print(f"   Response: {response}")

            print("\n🎉 All tests completed successfully!")

    except ConnectionRefusedError:
        print(f"❌ Connection refused. Make sure the MCP server is running on {uri}")
        print("   Start the server with: python -m src.vla.run_mcp_server")
        return False
    except Exception as e:
        print(f"❌ Error during test: {e}")
        return False

    return True


async def run_mcp_server_in_background():
    """Run the MCP server in the background for testing purposes."""
    import sys
    from pathlib import Path

    # Add the project root to the Python path
    project_root = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(project_root))

    from src.vla.run_mcp_server import run_mcp_server

    # Run the server in the background
    await run_mcp_server("localhost", 8080)


if __name__ == "__main__":
    print("Testing VLA MCP Server Connection")
    print("=" * 40)

    # For this test, we assume the server is already running
    # In a real scenario, you would start the server first
    success = asyncio.run(test_mcp_connection())

    if not success:
        print("\nTo run the MCP server, execute:")
        print("  python -m src.vla.run_mcp_server")