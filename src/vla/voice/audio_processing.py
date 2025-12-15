"""
Audio processing utilities for VLA system.

This module provides utilities for audio input/output, format conversion, and preprocessing.
"""
import os
import tempfile
import wave
import numpy as np
import sounddevice as sd
import soundfile as sf
from scipy import signal
from typing import Optional, Tuple, Union
import io
from pathlib import Path
from ..utils.logging import get_logger
from ..utils.errors import VoiceProcessingError
from ..config import VLAConfig


class AudioProcessor:
    """Utility class for audio processing operations."""

    def __init__(self):
        self.config = VLAConfig()
        self.logger = get_logger("AudioProcessor")
        self.sample_rate = 16000  # Standard sample rate for speech processing
        self.channels = 1  # Mono audio
        self.dtype = np.int16  # 16-bit audio

    def record_audio(self, duration: float = 5.0, filename: Optional[str] = None) -> str:
        """
        Record audio from the default microphone.

        Args:
            duration: Duration to record in seconds
            filename: Optional filename to save the recording (if None, saves to temp file)

        Returns:
            Path to the recorded audio file
        """
        try:
            self.logger.info(f"Recording audio for {duration} seconds")

            # Generate filename if not provided
            if filename is None:
                filename = os.path.join(
                    self.config.TEMP_DIR,
                    f"recorded_audio_{int(sd.get_status().time)}_temp.wav"
                )

            # Record audio
            audio_data = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=self.dtype
            )
            sd.wait()  # Wait until recording is finished

            # Save to file
            sf.write(filename, audio_data, self.sample_rate)

            self.logger.info(f"Audio recorded successfully to {filename}")
            self.logger.debug(f"Recorded {len(audio_data)} samples at {self.sample_rate}Hz, {self.channels} channel(s)")
            return filename

        except Exception as e:
            self.logger.error(f"Error recording audio: {str(e)}")
            raise VoiceProcessingError(f"Audio recording failed: {str(e)}")

    def load_audio(self, audio_path: str) -> Tuple[np.ndarray, int]:
        """
        Load audio from file.

        Args:
            audio_path: Path to the audio file

        Returns:
            Tuple of (audio_data, sample_rate)
        """
        try:
            audio_data, sample_rate = sf.read(audio_path)
            return audio_data, sample_rate
        except Exception as e:
            self.logger.error(f"Error loading audio file {audio_path}: {str(e)}")
            raise VoiceProcessingError(f"Audio loading failed: {str(e)}")

    def convert_audio_format(self, input_path: str, output_path: str, target_format: str = 'wav',
                           target_sample_rate: int = 16000, target_channels: int = 1) -> str:
        """
        Convert audio file to a different format with specified parameters.

        Args:
            input_path: Path to input audio file
            output_path: Path to output audio file
            target_format: Target format (e.g., 'wav', 'mp3')
            target_sample_rate: Target sample rate
            target_channels: Target number of channels

        Returns:
            Path to the converted audio file
        """
        try:
            # Load the original audio
            audio_data, original_sample_rate = self.load_audio(input_path)

            # Resample if needed
            if target_sample_rate != original_sample_rate:
                num_samples = int(len(audio_data) * target_sample_rate / original_sample_rate)
                audio_data = signal.resample(audio_data, num_samples)

            # Convert to mono if needed
            if target_channels == 1 and len(audio_data.shape) > 1:
                audio_data = audio_data.mean(axis=1)

            # Save the converted audio
            sf.write(output_path, audio_data, target_sample_rate)

            self.logger.info(f"Audio converted successfully: {input_path} -> {output_path}")
            return output_path

        except Exception as e:
            self.logger.error(f"Error converting audio format: {str(e)}")
            raise VoiceProcessingError(f"Audio format conversion failed: {str(e)}")

    def normalize_audio(self, audio_data: np.ndarray, target_db: float = -20.0) -> np.ndarray:
        """
        Normalize audio to a target loudness level.

        Args:
            audio_data: Input audio data
            target_db: Target loudness in dB

        Returns:
            Normalized audio data
        """
        try:
            # Calculate current RMS
            rms = np.sqrt(np.mean(audio_data ** 2))
            if rms == 0:
                return audio_data  # Return as is if audio is silent

            # Calculate target amplitude
            target_amplitude = 10 ** (target_db / 20.0)
            current_amplitude = rms
            gain = target_amplitude / current_amplitude

            # Apply gain
            normalized_audio = audio_data * gain

            # Clip if needed to prevent overflow
            normalized_audio = np.clip(normalized_audio, -1.0, 1.0)

            return normalized_audio

        except Exception as e:
            self.logger.error(f"Error normalizing audio: {str(e)}")
            raise VoiceProcessingError(f"Audio normalization failed: {str(e)}")

    def detect_silence(self, audio_data: np.ndarray, threshold: float = 0.01,
                      min_silence_duration: float = 0.5) -> list:
        """
        Detect silence segments in audio.

        Args:
            audio_data: Input audio data
            threshold: Amplitude threshold for silence detection
            min_silence_duration: Minimum duration of silence to detect (in seconds)

        Returns:
            List of tuples (start_time, end_time) for silence segments
        """
        try:
            # Calculate amplitude envelope
            amplitude_envelope = np.abs(audio_data)

            # Find samples below threshold
            silent_samples = amplitude_envelope < threshold

            # Find transitions between silent and non-silent
            transitions = np.diff(silent_samples.astype(int))
            start_silent = np.where(transitions == 1)[0] + 1  # Start of silence
            end_silent = np.where(transitions == -1)[0] + 1    # End of silence

            # Handle edge cases
            if silent_samples[0]:
                start_silent = np.insert(start_silent, 0, 0)
            if silent_samples[-1]:
                end_silent = np.append(end_silent, len(audio_data))

            # Convert to time segments
            silence_segments = []
            for start, end in zip(start_silent, end_silent):
                duration = (end - start) / self.sample_rate
                if duration >= min_silence_duration:
                    silence_segments.append((start / self.sample_rate, end / self.sample_rate))

            return silence_segments

        except Exception as e:
            self.logger.error(f"Error detecting silence: {str(e)}")
            raise VoiceProcessingError(f"Silence detection failed: {str(e)}")

    def preprocess_for_whisper(self, audio_path: str) -> str:
        """
        Preprocess audio to optimize for Whisper API.

        Args:
            audio_path: Path to input audio file

        Returns:
            Path to preprocessed audio file ready for Whisper
        """
        try:
            # Create output path in temp directory
            input_name = Path(audio_path).stem
            output_path = os.path.join(
                self.config.TEMP_DIR,
                f"{input_name}_preprocessed.wav"
            )

            # Convert to WAV format with Whisper-optimized parameters
            converted_path = self.convert_audio_format(
                audio_path,
                output_path,
                target_format='wav',
                target_sample_rate=16000,  # Whisper optimal sample rate
                target_channels=1          # Whisper works best with mono
            )

            # Load and normalize the converted audio
            audio_data, sample_rate = self.load_audio(converted_path)
            normalized_audio = self.normalize_audio(audio_data)

            # Save normalized audio
            sf.write(converted_path, normalized_audio, sample_rate)

            self.logger.info(f"Audio preprocessed for Whisper: {converted_path}")
            return converted_path

        except Exception as e:
            self.logger.error(f"Error preprocessing audio for Whisper: {str(e)}")
            raise VoiceProcessingError(f"Audio preprocessing failed: {str(e)}")

    def get_audio_info(self, audio_path: str) -> dict:
        """
        Get information about an audio file.

        Args:
            audio_path: Path to the audio file

        Returns:
            Dictionary with audio information
        """
        try:
            # Use soundfile to get basic info
            info = sf.info(audio_path)

            # Load audio to get additional metrics
            audio_data, _ = self.load_audio(audio_path)

            # Calculate additional metrics
            duration = len(audio_data) / info.samplerate
            rms_amplitude = np.sqrt(np.mean(audio_data ** 2))
            max_amplitude = np.max(np.abs(audio_data))

            return {
                'duration': duration,
                'sample_rate': info.samplerate,
                'channels': info.channels,
                'frames': info.frames,
                'format': info.format,
                'subtype': info.subtype,
                'rms_amplitude': rms_amplitude,
                'max_amplitude': max_amplitude
            }
        except Exception as e:
            self.logger.error(f"Error getting audio info: {str(e)}")
            raise VoiceProcessingError(f"Getting audio info failed: {str(e)}")


# Global audio processor instance
audio_processor = AudioProcessor()