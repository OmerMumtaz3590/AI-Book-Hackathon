"""
Whisper integration service for VLA system.

This module provides integration with OpenAI's Whisper API for voice-to-text conversion.
"""
import asyncio
import aiohttp
import os
from typing import Dict, Any, Optional
from pathlib import Path
import logging
import openai
from .base_service import BaseService
from ..models.voice_command import VoiceCommand, VoiceCommandStatus
from ..utils.errors import VoiceProcessingError
from ..utils.logging import get_logger
from ..utils.cache import whisper_cache


class WhisperService(BaseService):
    """Service for integrating with OpenAI Whisper API."""

    def __init__(self):
        super().__init__()
        self.logger = get_logger("WhisperService")

        # Initialize OpenAI client
        if not self.config.OPENAI_API_KEY:
            raise VoiceProcessingError("OpenAI API key is not configured")

        openai.api_key = self.config.OPENAI_API_KEY

        if self.config.OPENAI_API_BASE:
            openai.base_url = self.config.OPENAI_API_BASE

        if self.config.OPENAI_ORGANIZATION:
            openai.organization = self.config.OPENAI_ORGANIZATION

    async def process_audio_file(self, audio_file_path: str, language: Optional[str] = None) -> VoiceCommand:
        """
        Process an audio file using Whisper API and return a VoiceCommand object.

        Args:
            audio_file_path: Path to the audio file to process
            language: Optional language code (e.g., 'en', 'es', etc.)

        Returns:
            VoiceCommand object with transcription results
        """
        try:
            self.logger.info(f"Processing audio file: {audio_file_path}")
            self.logger.debug(f"Audio file size: {os.path.getsize(audio_file_path) if os.path.exists(audio_file_path) else 'N/A'} bytes")
            self.logger.debug(f"Language parameter: {language}")

            # Log API key presence without exposing the key itself
            api_key_status = "SET" if self.config.OPENAI_API_KEY else "NOT SET"
            self.logger.debug(f"OpenAI API key status: {api_key_status}")

            # Check cache first
            cached_result = await whisper_cache.get_cached_result(audio_file_path, language)
            if cached_result:
                self.logger.info(f"Using cached result for {audio_file_path}")

                voice_command = VoiceCommand(
                    id="",
                    audio_data_path=audio_file_path,
                    transcription=cached_result['text'],
                    confidence=cached_result.get('confidence', 0.0),
                    status=VoiceCommandStatus.PROCESSED
                )

                return voice_command

            # Validate file exists
            if not os.path.exists(audio_file_path):
                raise VoiceProcessingError(f"Audio file does not exist: {audio_file_path}")

            # Validate file type
            file_extension = Path(audio_file_path).suffix.lower()
            if file_extension not in ['.mp3', '.mp4', '.mpeg', '.mpga', '.m4a', '.wav', '.webm']:
                raise VoiceProcessingError(f"Unsupported audio format: {file_extension}")

            # Create VoiceCommand object
            voice_command = VoiceCommand(
                id="",
                audio_data_path=audio_file_path,
                status=VoiceCommandStatus.PENDING
            )

            self.logger.debug("Starting audio transcription process")

            # Transcribe the audio
            transcription_result = await self._transcribe_audio(audio_file_path, language)

            # Update VoiceCommand with results
            voice_command.transcription = transcription_result['text']
            voice_command.confidence = transcription_result.get('confidence', 0.0)
            voice_command.status = VoiceCommandStatus.PROCESSED

            # Cache the result for future use
            await whisper_cache.cache_result(audio_file_path, language, transcription_result)

            self.logger.info(f"Successfully processed audio file. Transcription: {voice_command.transcription[:50]}...")
            self.logger.debug(f"Transcription confidence: {voice_command.confidence:.3f}")
            self.logger.debug(f"Transcription length: {len(voice_command.transcription)} characters")

            return voice_command

        except Exception as e:
            self.logger.error(f"Error processing audio file {audio_file_path}: {str(e)}")
            self.logger.exception("Full traceback for audio processing error")  # Add full traceback
            error_msg = str(e)

            # Create a VoiceCommand with error status
            voice_command = VoiceCommand(
                id="",
                audio_data_path=audio_file_path,
                status=VoiceCommandStatus.FAILED,
                error_message=error_msg
            )

            return voice_command

    async def _transcribe_audio(self, audio_file_path: str, language: Optional[str] = None) -> Dict[str, Any]:
        """
        Internal method to transcribe audio using Whisper API.

        Args:
            audio_file_path: Path to the audio file
            language: Optional language code

        Returns:
            Dictionary containing transcription results
        """
        try:
            # Open the audio file
            with open(audio_file_path, 'rb') as audio_file:
                # Call Whisper API
                if language:
                    response = openai.audio.transcriptions.create(
                        model=self.config.WHISPER_MODEL,
                        file=audio_file,
                        language=language,
                        response_format="verbose_json"  # This provides more detailed response
                    )
                else:
                    response = openai.audio.transcriptions.create(
                        model=self.config.WHISPER_MODEL,
                        file=audio_file,
                        response_format="verbose_json"
                    )

            # Calculate confidence based on response (if available)
            confidence = self._calculate_confidence(response)

            return {
                'text': response.text,
                'confidence': confidence,
                'language': getattr(response, 'language', 'unknown'),
                'duration': getattr(response, 'duration', 0.0)
            }

        except Exception as e:
            self.logger.error(f"Error calling Whisper API: {str(e)}")
            raise VoiceProcessingError(f"Whisper API call failed: {str(e)}")

    def _calculate_confidence(self, response) -> float:
        """
        Calculate confidence score from Whisper response.

        Note: The actual Whisper API doesn't return confidence scores in the basic response,
        but this method provides a place to implement confidence calculation if using
        a different model or if OpenAI adds this feature.

        Args:
            response: The Whisper API response object

        Returns:
            Confidence score between 0.0 and 1.0
        """
        # For now, return a confidence based on multiple quality factors
        if not (hasattr(response, 'text') and response.text):
            return 0.1

        text = response.text.strip()
        if not text:
            return 0.1

        text_length = len(text)

        # Initialize confidence score
        confidence = 0.0

        # Factor 1: Text length (longer text generally indicates better quality)
        if text_length > 50:
            length_score = 0.4
        elif text_length > 20:
            length_score = 0.3
        elif text_length > 5:
            length_score = 0.2
        else:
            length_score = 0.1
        confidence += length_score

        # Factor 2: Text complexity (avoid repeated characters or simple patterns)
        unique_chars_ratio = len(set(text.lower())) / max(len(text), 1)
        if unique_chars_ratio > 0.5:  # More diverse characters
            complexity_score = 0.3
        elif unique_chars_ratio > 0.3:
            complexity_score = 0.2
        else:
            complexity_score = 0.05  # Likely repeated characters
        confidence += complexity_score

        # Factor 3: Common speech patterns
        words = text.split()
        avg_word_length = sum(len(word) for word in words) / max(len(words), 1) if words else 0
        if 3 <= avg_word_length <= 8:  # Typical word length
            word_score = 0.2
        elif 2 <= avg_word_length <= 10:  # Acceptable range
            word_score = 0.15
        else:
            word_score = 0.05  # Too short or too long words
        confidence += word_score

        # Factor 4: Punctuation (indicates structured speech)
        punctuation_chars = set('.,!?;:')
        punctuation_count = sum(1 for char in text if char in punctuation_chars)
        if punctuation_count > 0 and len(words) > 1:
            punctuation_score = 0.1
        else:
            punctuation_score = 0.05
        confidence += punctuation_score

        # Ensure confidence is between 0.0 and 1.0
        confidence = max(0.0, min(1.0, confidence))

        return confidence

    async def assess_transcription_quality(self, voice_command: VoiceCommand) -> Dict[str, Any]:
        """
        Perform detailed quality assessment of a transcription.

        Args:
            voice_command: VoiceCommand object to assess

        Returns:
            Dictionary with quality assessment results
        """
        transcription = voice_command.transcription
        assessment = {
            'is_valid': True,
            'confidence': voice_command.confidence,
            'issues': [],
            'suggestions': []
        }

        # Check if transcription is empty
        if not transcription.strip():
            assessment['is_valid'] = False
            assessment['issues'].append('Transcription is empty')
            assessment['suggestions'].append('Check audio quality and try again')

        # Check for potential issues
        if voice_command.confidence < self.config.WHISPER_TRANSCRIPTION_THRESHOLD:
            assessment['issues'].append(f'Confidence ({voice_command.confidence:.2f}) below threshold ({self.config.WHISPER_TRANSCRIPTION_THRESHOLD})')
            assessment['suggestions'].append('Improve audio quality or re-record command')

        # Check for repeated characters (potential transcription error)
        if len(transcription) > 10:
            repeated_chars = []
            for i in range(len(transcription) - 2):
                if transcription[i] == transcription[i+1] == transcription[i+2]:
                    repeated_chars.append(transcription[i])
            if repeated_chars:
                assessment['issues'].append(f'Found repeated characters: {set(repeated_chars)}')
                assessment['suggestions'].append('Audio may have interference or low quality')

        # Check for common filler words or noise indicators
        filler_words = ['um', 'uh', 'ah', 'er', 'like', 'you know']
        filler_count = sum(1 for word in transcription.lower().split() if word in filler_words)
        if filler_count > len(transcription.split()) * 0.3:  # More than 30% filler words
            assessment['issues'].append('High proportion of filler words detected')
            assessment['suggestions'].append('Speak more clearly and avoid filler words')

        return assessment

    async def validate_transcription_quality(self, voice_command: VoiceCommand) -> bool:
        """
        Validate that the transcription meets quality requirements.

        Args:
            voice_command: VoiceCommand object to validate

        Returns:
            True if transcription quality is acceptable, False otherwise
        """
        if voice_command.status != VoiceCommandStatus.PROCESSED:
            return False

        return voice_command.is_valid_transcription(self.config.WHISPER_TRANSCRIPTION_THRESHOLD)

    async def process_raw_audio_data(self, audio_data: bytes, file_extension: str = ".wav") -> VoiceCommand:
        """
        Process raw audio data by saving it to a temporary file and processing it.

        Args:
            audio_data: Raw audio data bytes
            file_extension: File extension for the temporary file

        Returns:
            VoiceCommand object with transcription results
        """
        # Create a temporary file
        temp_file_path = os.path.join(self.config.TEMP_DIR, f"temp_audio_{hash(audio_data)}{file_extension}")

        try:
            # Write audio data to temporary file
            with open(temp_file_path, 'wb') as temp_file:
                temp_file.write(audio_data)

            # Process the temporary file
            result = await self.process_audio_file(temp_file_path)

            return result
        finally:
            # Clean up the temporary file
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)