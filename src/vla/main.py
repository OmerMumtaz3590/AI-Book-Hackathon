#!/usr/bin/env python3
"""
Main VLA API Server Application

This module creates and runs the main FastAPI server for the VLA system,
integrating all API modules (voice, planning, action) into a single application.
"""

import asyncio
import os
import sys
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.action_api import action_api, robot_api
from .api.planning_api import planning_api
from .api.voice_api import voice_api
from .config import VLAConfig
from .utils.logging import setup_logging
from .utils.errors import VLAError


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    # Initialize configuration
    config = VLAConfig()

    # Setup logging
    logger = setup_logging("VLA_API_Server")

    # Validate configuration
    if not config.validate_config():
        logger.warning("Configuration validation issues detected")

    # Create FastAPI app
    app = FastAPI(
        title="VLA (Vision-Language-Action) System API",
        description="API for controlling humanoid robots through voice commands",
        version="1.0.0",
        root_path=os.getenv("API_ROOT_PATH", ""),
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # In production, specify exact origins
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register API routes
    action_api.register_routes(app)
    robot_api.register_routes(app)
    planning_api.register_routes(app)
    voice_api.register_routes(app)

    @app.get("/")
    async def root():
        """Root endpoint for health check."""
        return {
            "message": "VLA System API Server",
            "status": "running",
            "version": "1.0.0"
        }

    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        try:
            # Add any additional health checks here
            return {
                "status": "healthy",
                "timestamp": asyncio.get_event_loop().time(),
                "services": {
                    "voice_api": "available",
                    "planning_api": "available",
                    "action_api": "available",
                    "robot_api": "available"
                }
            }
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"error": {"code": "SERVICE_UNAVAILABLE", "message": str(e)}}
            )

    # Global exception handler
    @app.exception_handler(VLAError)
    async def vla_exception_handler(request, exc):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "VLA_ERROR",
                    "message": str(exc)
                }
            }
        )

    return app


def run_server(
    host: str = "0.0.0.0",
    port: int = 8000,
    reload: bool = False,
    log_level: str = "info"
):
    """
    Run the VLA API server.

    Args:
        host: Host address to bind to
        port: Port to run the server on
        reload: Enable auto-reload on code changes (development)
        log_level: Logging level for uvicorn
    """
    app = create_app()

    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=reload,
        log_level=log_level,
        timeout_keep_alive=30
    )


if __name__ == "__main__":
    # Parse command line arguments
    import argparse

    parser = argparse.ArgumentParser(description="VLA API Server")
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="Host address to bind to (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to run the server on (default: 8000)"
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload on code changes (development)"
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="info",
        choices=["debug", "info", "warning", "error"],
        help="Logging level for uvicorn (default: info)"
    )

    args = parser.parse_args()

    print(f"🚀 Starting VLA API Server on {args.host}:{args.port}")
    print(f"   Auto-reload: {'enabled' if args.reload else 'disabled'}")
    print(f"   Log level: {args.log_level}")

    run_server(
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level
    )