"""
Action execution API for VLA system.

This module provides API endpoints for executing actions and managing action sequences.
"""
import asyncio
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, status, Request
from fastapi.responses import JSONResponse
import json
from pydantic import BaseModel

from ..models.cognitive_plan import CognitivePlan
from ..models.ros2_action import ROS2Action
from ..models.humanoid_robot import HumanoidRobot
from ..core.vla_pipeline import VLAPipeline
from ..ros2.action_sequencer import ActionSequencer, ExecutionResult
from ..ros2.robot_interface import RobotInterface
from ..utils.logging import get_logger
from ..utils.errors import ExecutionError, RobotConnectionError
from ..config import VLAConfig


class ActionExecuteRequest(BaseModel):
    """Request model for action execution."""
    plan_id: str
    action_sequence: List[Dict[str, Any]]
    robot_id: str


class ActionExecuteResponse(BaseModel):
    """Response model for action execution."""
    execution_id: str
    status: str
    progress: List[Dict[str, Any]]


class ActionStatusResponse(BaseModel):
    """Response model for action status."""
    execution_id: str
    overall_status: str
    progress: List[Dict[str, Any]]
    completion_percentage: float


class RobotListResponse(BaseModel):
    """Response model for robot list."""
    robots: List[Dict[str, Any]]


class ActionAPI:
    """API class for action execution endpoints."""

    def __init__(self):
        self.config = VLAConfig()
        self.logger = get_logger("ActionAPI")
        self.vla_pipeline = VLAPipeline()
        self.action_sequencer = ActionSequencer()
        self.robot_interface = RobotInterface()

        # Store active executions (in production, use Redis or database)
        self.active_executions = {}

    async def execute_actions_endpoint(self, request: Request) -> Dict[str, Any]:
        """
        Execute a sequence of ROS 2 actions on a robot.

        Args:
            request: HTTP request with JSON body

        Returns:
            JSON response with execution results
        """
        try:
            # Parse the request body
            body = await request.json()
            plan_id = body.get('plan_id')
            raw_action_sequence = body.get('action_sequence', [])
            robot_id = body.get('robot_id')

            # Validate required fields
            if not raw_action_sequence:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={"error": {"code": "INVALID_INPUT", "message": "Action sequence is required"}}
                )

            if not robot_id:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={"error": {"code": "INVALID_INPUT", "message": "Robot ID is required"}}
                )

            # Convert raw actions to ROS2Action objects
            actions = []
            for idx, raw_action in enumerate(raw_action_sequence):
                action = ROS2Action(
                    id=raw_action.get('id', ''),
                    cognitive_plan_id=plan_id or '',
                    action_type=raw_action.get('action_type', 'unknown'),
                    parameters=raw_action.get('parameters', {}),
                    execution_order=raw_action.get('execution_order', idx),
                    timeout=raw_action.get('timeout', 10.0)
                )
                actions.append(action)

            # Create a mock CognitivePlan for execution
            from ..models.cognitive_plan import CognitivePlan, CognitivePlanStatus
            cognitive_plan = CognitivePlan(
                id=plan_id or '',
                voice_command_id='',
                plan_description='API-generated plan',
                action_sequence=actions,
                status=CognitivePlanStatus.APPROVED
            )

            # Execute the plan
            execution_result = await self.action_sequencer.execute_plan(cognitive_plan)

            # Generate execution ID
            execution_id = f"exec_{hash(str(raw_action_sequence))}_{int(asyncio.get_event_loop().time())}"

            # Store execution in active executions
            self.active_executions[execution_id] = {
                'plan_id': plan_id,
                'robot_id': robot_id,
                'actions': raw_action_sequence,
                'result': execution_result,
                'status': 'completed' if execution_result.success else 'failed',
                'timestamp': asyncio.get_event_loop().time()
            }

            # Prepare response
            progress = []
            for i, action in enumerate(cognitive_plan.action_sequence):
                progress.append({
                    "action_id": action.id,
                    "status": action.status.value,
                    "result": "completed" if i < execution_result.completed_actions else "pending",
                    "timestamp": asyncio.get_event_loop().time()
                })

            response_data = {
                "execution_id": execution_id,
                "status": "completed" if execution_result.success else "failed",
                "progress": progress,
                "completed_actions": execution_result.completed_actions,
                "total_actions": execution_result.total_actions,
                "execution_log": execution_result.execution_log
            }

            self.logger.info(f"Action execution completed. ID: {execution_id}, Success: {execution_result.success}")
            return JSONResponse(content=response_data, status_code=status.HTTP_200_OK)

        except HTTPException:
            # Re-raise HTTP exceptions as-is
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error in action execution: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": {"code": "INTERNAL_ERROR", "message": "Internal server error occurred"}}
            )

    async def get_action_status_endpoint(self, execution_id: str) -> Dict[str, Any]:
        """
        Get the status of an action execution.

        Args:
            execution_id: ID of the execution to check

        Returns:
            JSON response with status information
        """
        try:
            if execution_id not in self.active_executions:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={"error": {"code": "RESOURCE_NOT_FOUND", "message": f"Execution {execution_id} not found"}}
                )

            execution = self.active_executions[execution_id]

            # Calculate completion percentage
            total_actions = len(execution['actions'])
            completed_actions = execution['result'].completed_actions if execution['result'] else 0
            completion_percentage = (completed_actions / total_actions * 100) if total_actions > 0 else 0

            # Prepare progress information
            progress = []
            for i, raw_action in enumerate(execution['actions']):
                status_str = "completed" if i < completed_actions else "pending"
                progress.append({
                    "action_id": raw_action.get('id', f'action_{i}'),
                    "status": status_str,
                    "result": "completed" if i < completed_actions else "pending",
                    "timestamp": execution['timestamp']
                })

            response_data = {
                "execution_id": execution_id,
                "overall_status": execution['status'],
                "progress": progress,
                "completion_percentage": completion_percentage
            }

            self.logger.info(f"Retrieved status for execution: {execution_id}")
            return JSONResponse(content=response_data, status_code=status.HTTP_200_OK)

        except HTTPException:
            # Re-raise HTTP exceptions as-is
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error getting action status: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": {"code": "INTERNAL_ERROR", "message": "Internal server error occurred"}}
            )

    def register_routes(self, app: FastAPI):
        """
        Register action API routes with the FastAPI application.

        Args:
            app: FastAPI application instance
        """
        # POST /actions/execute - Execute action sequence on robot
        app.add_api_route(
            "/actions/execute",
            self.execute_actions_endpoint,
            methods=["POST"],
            tags=["Action Execution"],
            summary="Execute action sequence on robot",
            description="Execute a sequence of ROS 2 actions on a humanoid robot"
        )

        # GET /actions/status/{execution_id} - Get status of action execution
        app.add_api_route(
            "/actions/status/{execution_id}",
            self.get_action_status_endpoint,
            methods=["GET"],
            tags=["Action Execution"],
            summary="Get status of action execution",
            description="Check the status of an ongoing action execution by execution ID"
        )


class RobotAPI:
    """API class for robot management endpoints."""

    def __init__(self):
        self.config = VLAConfig()
        self.logger = get_logger("RobotAPI")
        self.robot_interface = RobotInterface()

    async def get_robot_list_endpoint(self) -> Dict[str, Any]:
        """
        Get a list of available humanoid robots.

        Returns:
            JSON response with robot list
        """
        try:
            self.logger.info("Retrieving robot list")

            # Get available robots (in this implementation, just the one we're connected to)
            try:
                current_robot = await self.robot_interface.get_robot_status()
                robots = [current_robot]
            except RobotConnectionError:
                # If we can't get the current robot status, return an empty list
                robots = []

            # For a multi-robot system, we would discover robots on the ROS network
            # This is simulated with a single robot for now
            robot_list = []
            for robot in robots:
                robot_list.append({
                    "id": robot.id,
                    "name": robot.name,
                    "model": robot.model,
                    "status": robot.status.value,
                    "capabilities": robot.capabilities,
                    "connection_status": robot.connection_status
                })

            response_data = {
                "robots": robot_list
            }

            self.logger.info(f"Retrieved robot list with {len(robot_list)} robots")
            return JSONResponse(content=response_data, status_code=status.HTTP_200_OK)

        except Exception as e:
            self.logger.error(f"Unexpected error getting robot list: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": {"code": "INTERNAL_ERROR", "message": "Internal server error occurred"}}
            )

    async def execute_single_action_endpoint(self, robot_id: str, request: Request) -> Dict[str, Any]:
        """
        Execute a single action on a specific robot.

        Args:
            robot_id: ID of the robot to execute the action on
            request: HTTP request with JSON body containing action details

        Returns:
            JSON response with execution result
        """
        try:
            body = await request.json()
            action_type = body.get('action_type')
            parameters = body.get('parameters', {})

            # Validate required fields
            if not action_type:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={"error": {"code": "INVALID_INPUT", "message": "Action type is required"}}
                )

            # Execute the action
            success = await self.robot_interface.execute_action(action_type, parameters)

            response_data = {
                "robot_id": robot_id,
                "action_type": action_type,
                "parameters": parameters,
                "success": success,
                "timestamp": asyncio.get_event_loop().time()
            }

            self.logger.info(f"Single action execution completed. Robot: {robot_id}, Action: {action_type}, Success: {success}")
            return JSONResponse(content=response_data, status_code=status.HTTP_200_OK)

        except HTTPException:
            # Re-raise HTTP exceptions as-is
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error in single action execution: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": {"code": "INTERNAL_ERROR", "message": "Internal server error occurred"}}
            )

    def register_routes(self, app: FastAPI):
        """
        Register robot API routes with the FastAPI application.

        Args:
            app: FastAPI application instance
        """
        # GET /robot/list - Get list of available robots
        app.add_api_route(
            "/robot/list",
            self.get_robot_list_endpoint,
            methods=["GET"],
            tags=["Robot Management"],
            summary="Get list of available robots",
            description="Retrieve a list of all available humanoid robots"
        )

        # POST /robot/{robot_id}/execute - Execute action on specific robot
        app.add_api_route(
            "/robot/{robot_id}/execute",
            self.execute_single_action_endpoint,
            methods=["POST"],
            tags=["Robot Management"],
            summary="Execute action on robot",
            description="Execute a single action on a specific humanoid robot"
        )


# Global API instances
action_api = ActionAPI()
robot_api = RobotAPI()