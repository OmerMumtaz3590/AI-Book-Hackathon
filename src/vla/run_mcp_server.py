"""
MCP (Model Context Protocol) Server Implementation for VLA System

This module implements a complete MCP server that allows Claude to interact with
the VLA (Vision-Language-Action) system. The server listens for MCP requests and
forwards them to the appropriate VLA system components.
"""

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import websockets
from pydantic import BaseModel

# Add the project root to the Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.vla.mcp_server import vla_mcp_service, MCPRequest, MCPResponse


class MCPConfig:
    """Configuration for the MCP server."""

    def __init__(self):
        self.host = "localhost"
        self.port = 8080
        self.max_connections = 10
        self.timeout = 30


class MCPServer:
    """MCP server implementation."""

    def __init__(self, config: Optional[MCPConfig] = None):
        self.config = config or MCPConfig()
        self.logger = logging.getLogger("MCPServer")
        self.active_connections = set()

    async def handle_client(self, websocket, path):
        """Handle an incoming client connection."""
        self.active_connections.add(websocket)
        self.logger.info(f"New MCP client connected: {websocket.remote_address}")

        try:
            async for message in websocket:
                try:
                    # Process the incoming message
                    response = await self.process_message(message)

                    # Send response back to client
                    await websocket.send(response)

                except json.JSONDecodeError:
                    error_response = MCPResponse(
                        error={
                            "code": "PARSE_ERROR",
                            "message": "Invalid JSON in request"
                        }
                    )
                    await websocket.send(error_response.model_dump_json())

                except Exception as e:
                    self.logger.error(f"Error processing message: {e}", exc_info=True)
                    error_response = MCPResponse(
                        error={
                            "code": "INTERNAL_ERROR",
                            "message": str(e)
                        }
                    )
                    await websocket.send(error_response.model_dump_json())

        except websockets.exceptions.ConnectionClosed:
            self.logger.info(f"Client connection closed: {websocket.remote_address}")

        except Exception as e:
            self.logger.error(f"Error in client handler: {e}", exc_info=True)

        finally:
            self.active_connections.discard(websocket)
            self.logger.info(f"Client disconnected: {websocket.remote_address}")

    async def process_message(self, message: str) -> str:
        """Process an incoming MCP message and return the response."""
        try:
            # Parse the incoming message
            request_dict = json.loads(message)
            request = MCPRequest(**request_dict)

            # Handle the request using the VLA MCP service
            response = await vla_mcp_service.handle_request(request)

            return response.model_dump_json()

        except Exception as e:
            self.logger.error(f"Error processing message: {e}", exc_info=True)
            error_response = MCPResponse(
                error={
                    "code": "INTERNAL_ERROR",
                    "message": str(e)
                }
            )
            return error_response.model_dump_json()

    async def start_server(self):
        """Start the MCP server."""
        self.logger.info(f"Starting MCP server on {self.config.host}:{self.config.port}")

        # Create the WebSocket server
        server = await websockets.serve(
            self.handle_client,
            self.config.host,
            self.config.port,
            max_connections=self.config.max_connections,
            timeout=self.config.timeout
        )

        self.logger.info(f"MCP server started successfully on {self.config.host}:{self.config.port}")

        # Wait for the server to close
        await server.wait_closed()

    async def stop_server(self):
        """Stop the MCP server and close all connections."""
        self.logger.info("Stopping MCP server...")

        # Close all active connections
        if self.active_connections:
            for websocket in self.active_connections.copy():
                await websocket.close(code=1001, reason="Server shutting down")

        self.logger.info("MCP server stopped")


def setup_logging():
    """Set up logging for the MCP server."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


async def run_mcp_server(host: str = "localhost", port: int = 8080):
    """Run the MCP server."""
    setup_logging()

    config = MCPConfig()
    config.host = host
    config.port = port

    server = MCPServer(config)

    try:
        await server.start_server()
    except KeyboardInterrupt:
        print("\nShutting down MCP server...")
        await server.stop_server()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="VLA MCP Server")
    parser.add_argument(
        "--host",
        type=str,
        default="localhost",
        help="Host address to bind to (default: localhost)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Port to run the server on (default: 8080)"
    )

    args = parser.parse_args()

    print(f"🚀 Starting VLA MCP Server on {args.host}:{args.port}")
    print("This server allows Claude to interact with the VLA system")

    try:
        asyncio.run(run_mcp_server(args.host, args.port))
    except KeyboardInterrupt:
        print("\nMCP server stopped by user")