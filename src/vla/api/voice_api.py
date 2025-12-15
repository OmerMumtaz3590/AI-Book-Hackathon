"""
Voice processing API for VLA system.

This module provides API endpoints for voice processing functionality.
"""
import asyncio
from typing import Dict, Any, Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, status
from fastapi.responses import JSONResponse
import tempfile
import os
from pathlib import Path
from pydantic import BaseModel

from ..models.voice_command import VoiceCommand, VoiceCommandStatus
from ..services.whisper_service import WhisperService
from ..voice.audio_processing import audio_processor
from ..utils.logging import get_logger
from ..utils.errors import VoiceProcessingError
from ..config import VLAConfig


class VoiceProcessRequest(BaseModel):
    """Request model for voice processing."""
    language: Optional[str] = None


class VoiceProcessResponse(BaseModel):
    """Response model for voice processing."""
    id: str
    transcription: str
    confidence: float
    status: str
    timestamp: str
    error_message: Optional[str] = None


class VoiceStatusResponse(BaseModel):
    """Response model for voice processing status."""
    id: str
    status: str
    transcription: Optional[str]
    confidence: Optional[float]
    timestamp: str


class VoiceAPI:
    """API class for voice processing endpoints."""

    def __init__(self):
        self.config = VLAConfig()
        self.logger = get_logger("VoiceAPI")
        self.whisper_service = WhisperService()
        self.processing_jobs = {}  # In-memory job tracking (use Redis in production)

    async def validate_audio_file(self, audio_file: UploadFile) -> None:
        """
        Validate uploaded audio file.

        Args:
            audio_file: Uploaded audio file to validate

        Raises:
            HTTPException: If validation fails
        """
        # Check file size (limit to 25MB, which is Whisper's limit)
        # Note: FastAPI doesn't provide file size directly, so we'll check after reading
        if hasattr(audio_file, 'size') and audio_file.size and audio_file.size > 25 * 1024 * 1024:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail={"error": {"code": "INVALID_INPUT", "message": "Audio file too large (max 25MB)"}}
            )

        # Check file extension
        file_extension = Path(audio_file.filename).suffix.lower()
        allowed_extensions = {'.mp3', '.mp4', '.mpeg', '.mpga', '.m4a', '.wav', '.webm'}
        if file_extension not in allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"error": {"code": "INVALID_INPUT", "message": f"Unsupported audio format: {file_extension}. Supported formats: {', '.join(allowed_extensions)}"}}
            )


    async def process_voice_endpoint(self, audio_file: UploadFile = File(...),
                                   language: str = Form(None)) -> Dict[str, Any]:
        """
        Process uploaded audio file and return transcription.

        Args:
            audio_file: Uploaded audio file
            language: Optional language code

        Returns:
            JSON response with transcription results
        """
        try:
            # Validate inputs first
            await self.validate_audio_file(audio_file)

            # Validate language parameter
            if language and len(language) != 2:  # Basic language code validation
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={"error": {"code": "INVALID_INPUT", "message": "Language code must be 2 characters (e.g., 'en', 'es')"}}
                )

            self.logger.info(f"Processing voice command: {audio_file.filename}")

            # Create a temporary file to save the uploaded audio
            temp_dir = self.config.TEMP_DIR
            temp_filename = f"temp_{hash(audio_file.filename)}_{audio_file.filename}"
            temp_path = os.path.join(temp_dir, temp_filename)

            # Save uploaded file to temporary location
            content = await audio_file.read()

            # Check file size after reading
            if len(content) > 25 * 1024 * 1024:  # 25MB limit
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail={"error": {"code": "INVALID_INPUT", "message": "Audio file too large (max 25MB)"}}
                )

            with open(temp_path, 'wb') as temp_file:
                temp_file.write(content)

            try:
                # Preprocess audio for Whisper (convert to optimal format)
                preprocessed_path = audio_processor.preprocess_for_whisper(temp_path)

                # Process with Whisper service
                voice_command = await self.whisper_service.process_audio_file(
                    preprocessed_path,
                    language=language
                )

                # Validate the result meets quality requirements
                if voice_command.status == VoiceCommandStatus.FAILED:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail={"error": {"code": "VOICE_PROCESSING_ERROR", "message": voice_command.error_message or "Voice processing failed"}}
                    )

                # Check if transcription meets quality threshold
                is_quality_valid = await self.whisper_service.validate_transcription_quality(voice_command)
                if not is_quality_valid and voice_command.status == VoiceCommandStatus.PROCESSED:
                    self.logger.warning(f"Transcription quality below threshold for command {voice_command.id}")

                # Return response
                response_data = {
                    "id": voice_command.id,
                    "transcription": voice_command.transcription,
                    "confidence": voice_command.confidence,
                    "status": voice_command.status.value,
                    "timestamp": voice_command.timestamp.isoformat(),
                    "error_message": voice_command.error_message
                }

                self.logger.info(f"Voice processing completed. ID: {voice_command.id}")
                return JSONResponse(content=response_data, status_code=status.HTTP_200_OK)

            finally:
                # Clean up temporary files
                for temp_file in [temp_path, preprocessed_path]:
                    if os.path.exists(temp_file):
                        try:
                            os.remove(temp_file)
                        except OSError:
                            pass  # Don't fail if cleanup fails

        except HTTPException:
            # Re-raise HTTP exceptions as-is
            raise
        except VoiceProcessingError as e:
            self.logger.error(f"Voice processing error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"error": {"code": "VOICE_PROCESSING_ERROR", "message": str(e)}}
            )
        except Exception as e:
            self.logger.error(f"Unexpected error in voice processing: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": {"code": "INTERNAL_ERROR", "message": "Internal server error occurred"}}
            )

    async def get_voice_status_endpoint(self, command_id: str) -> Dict[str, Any]:
        """
        Get the status of a voice processing job.

        Args:
            command_id: ID of the voice command to check

        Returns:
            JSON response with status information
        """
        try:
            # In a real implementation, this would check a database or cache
            # For now, we'll return a not found response
            # This would be enhanced in a full implementation
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": {"code": "RESOURCE_NOT_FOUND", "message": f"Voice command {command_id} not found"}}
            )
        except HTTPException:
            raise
        except Exception as e:
            self.logger.error(f"Error getting voice status: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={"error": {"code": "INTERNAL_ERROR", "message": "Internal server error occurred"}}
            )

    def register_routes(self, app: FastAPI):
        """
        Register voice API routes with the FastAPI application.

        Args:
            app: FastAPI application instance
        """
        # POST /voice/process - Process audio and return transcription
        app.add_api_route(
            "/voice/process",
            self.process_voice_endpoint,
            methods=["POST"],
            tags=["Voice Processing"],
            summary="Process voice command and return transcription",
            description="Upload an audio file to be processed by the Whisper API for transcription"
        )

        # GET /voice/status/{command_id} - Get status of voice processing job
        app.add_api_route(
            "/voice/status/{command_id}",
            self.get_voice_status_endpoint,
            methods=["GET"],
            tags=["Voice Processing"],
            summary="Get status of voice processing job",
            description="Check the status of a voice processing job by command ID"
        )


# Global voice API instance
voice_api = VoiceAPI()