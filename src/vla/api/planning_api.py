"""
Planning API for VLA system.

This module provides API endpoints for cognitive planning functionality.
"""
import asyncio
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, status, Request
from fastapi.responses import JSONResponse
import json
from pydantic import BaseModel

from ..models.voice_command import VoiceCommand
from ..models.cognitive_plan import CognitivePlan
from ..models.ros2_action import ROS2Action
from ..services.cognitive_planning import CognitivePlanningService
from ..utils.logging import get_logger
from ..utils.errors import PlanningError
from ..config import VLAConfig


class PlanningGenerateRequest(BaseModel):
    """Request model for planning generation."""
    voice_command_id: str
    transcription: str
    robot_capabilities: Optional[List[str]] = None


class PlanningGenerateResponse(BaseModel):
    """Response model for planning generation."""
    id: str
    voice_command_id: str
    plan_description: str
    action_sequence: List[Dict[str, Any]]
    timestamp: str
    status: str
    execution_log: Optional[str] = None


class PlanningValidateRequest(BaseModel):
    """Request model for plan validation."""
    plan_id: str
    action_sequence: List[Dict[str, Any]]


class PlanningValidateResponse(BaseModel):
    """Response model for plan validation."""
    plan_id: str
    is_valid: bool
    issues: List[str]
    suggestions: List[str]


class PlanningAPI:
    """API class for cognitive planning endpoints."""

    def __init__(self):
        self.config = VLAConfig()
        self.logger = get_logger("PlanningAPI")
        self.planning_service = CognitivePlanningService()

    async def generate_plan_endpoint(self, request: Request) -> Dict[str, Any]:
        """
        Generate a cognitive plan from a voice command transcription.

        Args:
            request: HTTP request with JSON body

        Returns:
            JSON response with cognitive plan
        """
        try:
            # Parse the request body
            body = await request.json()
            voice_command_id = body.get('voice_command_id')
            transcription = body.get('transcription')
            robot_capabilities = body.get('robot_capabilities', [])

            # Validate required fields
            if not transcription or not transcription.strip():
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={"error": {"code": "INVALID_INPUT", "message": "Transcription is required and cannot be empty"}}
                )

            # Create a mock VoiceCommand object (in a real system, this would come from a database)
            from ..models.voice_command import VoiceCommandStatus
            voice_command = VoiceCommand(
                id=voice_command_id or "",
                audio_data_path="",
                transcription=transcription,
                status=VoiceCommandStatus.PROCESSED if voice_command_id else VoiceCommandStatus.PENDING
            )

            # Generate the cognitive plan
            cognitive_plan = await self.planning_service.generate_plan(
                voice_command,
                robot_capabilities
            )

            # Validate the generated plan
            validation_result = await self.planning_service.validate_plan(cognitive_plan)

            if not validation_result['is_valid']:
                self.logger.warning(f"Generated plan has validation issues: {validation_result['issues']}")

            # Convert the plan to response format
            response_data = {
                "id": cognitive_plan.id,
                "voice_command_id": cognitive_plan.voice_command_id,
                "plan_description": cognitive_plan.plan_description,
                "action_sequence": [action.to_dict() for action in cognitive_plan.action_sequence],
                "timestamp": cognitive_plan.timestamp.isoformat(),
                "status": cognitive_plan.status.value,
                "execution_log": cognitive_plan.execution_log
            }

            self.logger.info(f"Generated cognitive plan with {len(cognitive_plan.action_sequence)} actions for command: {transcription[:50]}...")
            return JSONResponse(content=response_data, status_code=status.HTTP_200_OK)

        except HTTPException:
            # Re-raise HTTP exceptions as-is
            raise
        except PlanningError as e:
            self.logger.error(f"Planning error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"error": {"code": "PLANNING_ERROR", "message": str(e)}}
            )
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in request: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": {"code": "INVALID_INPUT", "message": "Invalid JSON in request body"}}
            )
        except Exception as e:
            self.logger.error(f"Unexpected error in planning generation: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": {"code": "INTERNAL_ERROR", "message": "Internal server error occurred"}}
            )

    async def validate_plan_endpoint(self, request: Request) -> Dict[str, Any]:
        """
        Validate a cognitive plan before execution.

        Args:
            request: HTTP request with JSON body

        Returns:
            JSON response with validation results
        """
        try:
            # Parse the request body
            body = await request.json()
            plan_id = body.get('plan_id')
            raw_action_sequence = body.get('action_sequence', [])

            # Validate required fields
            if not raw_action_sequence:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={"error": {"code": "INVALID_INPUT", "message": "Action sequence is required"}}
                )

            # Convert raw actions to ROS2Action objects for validation
            actions = []
            for raw_action in raw_action_sequence:
                action = ROS2Action(
                    id=raw_action.get('id', ''),
                    cognitive_plan_id=plan_id or '',
                    action_type=raw_action.get('action_type', 'unknown'),
                    parameters=raw_action.get('parameters', {}),
                    execution_order=raw_action.get('execution_order', 0),
                    timeout=raw_action.get('timeout', 10.0)
                )
                actions.append(action)

            # Create a mock CognitivePlan for validation
            mock_plan = CognitivePlan(
                id=plan_id or '',
                voice_command_id='',
                plan_description='Validation mock',
                action_sequence=actions
            )

            # Validate the plan
            validation_result = await self.planning_service.validate_plan(mock_plan)

            # Prepare response
            response_data = {
                "plan_id": plan_id,
                "is_valid": validation_result['is_valid'],
                "issues": validation_result['issues'],
                "suggestions": validation_result['suggestions']
            }

            self.logger.info(f"Plan validation completed. Valid: {validation_result['is_valid']}")
            return JSONResponse(content=response_data, status_code=status.HTTP_200_OK)

        except HTTPException:
            # Re-raise HTTP exceptions as-is
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error in plan validation: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": {"code": "INTERNAL_ERROR", "message": "Internal server error occurred"}}
            )

    def register_routes(self, app: FastAPI):
        """
        Register planning API routes with the FastAPI application.

        Args:
            app: FastAPI application instance
        """
        # POST /planning/generate - Generate cognitive plan from voice command
        app.add_api_route(
            "/planning/generate",
            self.generate_plan_endpoint,
            methods=["POST"],
            tags=["Cognitive Planning"],
            summary="Generate cognitive plan from voice command",
            description="Generate a sequence of robot actions from a natural language command"
        )

        # POST /planning/validate - Validate a cognitive plan
        app.add_api_route(
            "/planning/validate",
            self.validate_plan_endpoint,
            methods=["POST"],
            tags=["Cognitive Planning"],
            summary="Validate a cognitive plan",
            description="Validate a cognitive plan before execution"
        )


# Global planning API instance
planning_api = PlanningAPI()