"""
MCP (Model Context Protocol) Server for VLA System

This module implements an MCP server that allows Claude to interact with
the VLA (Vision-Language-Action) system through standardized protocol calls.
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from .api.action_api import ActionAPI, RobotAPI
from .api.planning_api import PlanningAPI
from .api.voice_api import VoiceAPI
from .core.vla_pipeline import VLAPipeline
from .config import VLAConfig


class MCPRequest(BaseModel):
    """Base model for MCP requests."""
    method: str
    params: Dict[str, Any]
    id: Optional[str] = None


class MCPResponse(BaseModel):
    """Base model for MCP responses."""
    result: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None
    id: Optional[str] = None


class VLAMCPService:
    """MCP service for VLA system integration."""

    def __init__(self):
        self.config = VLAConfig()
        self.action_api = ActionAPI()
        self.robot_api = RobotAPI()
        self.planning_api = PlanningAPI()
        self.voice_api = VoiceAPI()
        self.vla_pipeline = VLAPipeline()
        self.logger = logging.getLogger("VLAMCPService")

        # Initialize the VLA pipeline
        asyncio.create_task(self._initialize_pipeline())

    async def _initialize_pipeline(self):
        """Initialize the VLA pipeline."""
        try:
            await self.vla_pipeline.initialize()
            self.logger.info("VLA pipeline initialized for MCP service")
        except Exception as e:
            self.logger.error(f"Failed to initialize VLA pipeline: {e}")

    async def handle_request(self, request: MCPRequest) -> MCPResponse:
        """Handle an incoming MCP request."""
        try:
            method = request.method
            params = request.params

            self.logger.info(f"Handling MCP request: {method}")

            # Route to appropriate handler based on method
            if method == "vla/execute_action":
                result = await self._handle_execute_action(params)
            elif method == "vla/generate_plan":
                result = await self._handle_generate_plan(params)
            elif method == "vla/process_voice":
                result = await self._handle_process_voice(params)
            elif method == "vla/get_robot_status":
                result = await self._handle_get_robot_status(params)
            elif method == "vla/get_capabilities":
                result = await self._handle_get_capabilities()
            elif method == "mcp/initialize":
                result = await self._handle_initialize()
            elif method == "mcp/capabilities/list":
                result = await self._handle_list_capabilities()
            else:
                return MCPResponse(
                    error={
                        "code": "METHOD_NOT_FOUND",
                        "message": f"Method {method} not supported"
                    },
                    id=request.id
                )

            return MCPResponse(result=result, id=request.id)

        except Exception as e:
            self.logger.error(f"Error handling MCP request: {e}", exc_info=True)
            return MCPResponse(
                error={
                    "code": "INTERNAL_ERROR",
                    "message": str(e)
                },
                id=request.id
            )

    async def _handle_initialize(self) -> Dict[str, Any]:
        """Handle MCP initialization."""
        return {
            "status": "initialized",
            "capabilities": [
                "vla/execute_action",
                "vla/generate_plan",
                "vla/process_voice",
                "vla/get_robot_status",
                "vla/get_capabilities"
            ]
        }

    async def _handle_list_capabilities(self) -> Dict[str, Any]:
        """List MCP capabilities."""
        return {
            "prompts": [],
            "tools": [
                {
                    "name": "vla_execute_action",
                    "description": "Execute an action on the humanoid robot",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "action_type": {"type": "string"},
                            "parameters": {"type": "object"},
                            "robot_id": {"type": "string"}
                        },
                        "required": ["action_type", "parameters", "robot_id"]
                    }
                },
                {
                    "name": "vla_generate_plan",
                    "description": "Generate a cognitive plan from a voice command",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "transcription": {"type": "string"},
                            "robot_capabilities": {"type": "array", "items": {"type": "string"}}
                        },
                        "required": ["transcription"]
                    }
                },
                {
                    "name": "vla_process_voice",
                    "description": "Process voice command and return transcription",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "audio_data": {"type": "string"},
                            "language": {"type": "string"}
                        }
                    }
                },
                {
                    "name": "vla_get_robot_status",
                    "description": "Get the status of the humanoid robot",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "robot_id": {"type": "string"}
                        }
                    }
                }
            ]
        }

    async def _handle_execute_action(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle action execution request."""
        action_type = params.get('action_type')
        parameters = params.get('parameters', {})
        robot_id = params.get('robot_id', 'default_robot')

        if not action_type:
            raise ValueError("action_type is required")

        # Execute the action on the robot
        success = await self.robot_api.execute_single_action_endpoint(robot_id, MockRequest({
            'action_type': action_type,
            'parameters': parameters
        }))

        return {
            "success": success.get('success', False),
            "robot_id": robot_id,
            "action_type": action_type,
            "result": success
        }

    async def _handle_generate_plan(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle cognitive plan generation request."""
        transcription = params.get('transcription')
        robot_capabilities = params.get('robot_capabilities', [])

        if not transcription:
            raise ValueError("transcription is required")

        # Generate the plan
        result = await self.planning_api.generate_plan_endpoint(MockRequest({
            'transcription': transcription,
            'robot_capabilities': robot_capabilities
        }))

        return {
            "plan_id": result.get('id'),
            "transcription": transcription,
            "action_sequence": result.get('action_sequence', []),
            "status": result.get('status')
        }

    async def _handle_process_voice(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle voice processing request."""
        # This would typically process audio data, but for MCP we'll simulate
        # with a text transcription if provided
        transcription = params.get('transcription', params.get('text', ''))

        if transcription:
            # Return the transcription as if it was processed from audio
            return {
                "id": "mcp_voice_cmd_1",
                "transcription": transcription,
                "confidence": 1.0,  # Perfect confidence for text input
                "status": "processed"
            }
        else:
            raise ValueError("Either transcription or text parameter is required")

    async def _handle_get_robot_status(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle robot status request."""
        robot_list = await self.robot_api.get_robot_list_endpoint()
        return robot_list

    async def _handle_get_capabilities(self) -> Dict[str, Any]:
        """Handle capabilities request."""
        return {
            "robot_capabilities": [
                "arm_manipulation",
                "mobile_base",
                "camera_vision",
                "grasping",
                "navigation",
                "object_recognition"
            ],
            "system_capabilities": [
                "voice_processing",
                "cognitive_planning",
                "action_execution",
                "ros2_integration"
            ]
        }


class MockRequest:
    """Mock request object for API compatibility."""

    def __init__(self, json_data: Dict[str, Any]):
        self._json_data = json_data

    async def json(self):
        return self._json_data


# Global MCP service instance
vla_mcp_service = VLAMCPService()


async def process_mcp_request(request_json: str) -> str:
    """Process an MCP request and return the response as JSON."""
    try:
        request_dict = json.loads(request_json)
        request = MCPRequest(**request_dict)

        response = await vla_mcp_service.handle_request(request)
        return response.model_dump_json()
    except Exception as e:
        error_response = MCPResponse(
            error={
                "code": "PARSE_ERROR",
                "message": f"Error parsing request: {str(e)}"
            }
        )
        return error_response.model_dump_json()