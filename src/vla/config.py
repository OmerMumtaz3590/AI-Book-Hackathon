"""
Configuration module for VLA system.

This module handles configuration for API keys, ROS 2 parameters, and other settings.
"""
import os
from typing import Optional
import logging


# Global configuration instance
_config_instance = None

def _get_config():
    """Get or create the global config instance."""
    global _config_instance
    if _config_instance is None:
        _config_instance = _VLAConfigImpl()
    return _config_instance


def _clear_config_cache():
    """Clear the global config cache - for testing purposes."""
    global _config_instance
    _config_instance = None


class _VLAConfigImpl:
    """Internal implementation of VLAConfig."""

    def __init__(self):
        # OpenAI API configuration
        self.OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
        self.WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "whisper-1")
        self.OPENAI_API_BASE: Optional[str] = os.getenv("OPENAI_API_BASE")  # For custom endpoints
        self.OPENAI_ORGANIZATION: Optional[str] = os.getenv("OPENAI_ORGANIZATION")

        # ROS 2 configuration
        self.ROS_DOMAIN_ID: int = int(os.getenv("ROS_DOMAIN_ID", "0"))
        self.ROS_NAMESPACE: str = os.getenv("ROS_NAMESPACE", "/vla")
        self.ROS_CONTEXT: str = os.getenv("ROS_CONTEXT", "default")

        # Performance and accuracy settings
        self.WHISPER_TRANSCRIPTION_THRESHOLD: float = float(os.getenv("WHISPER_TRANSCRIPTION_THRESHOLD", "0.85"))
        self.LLM_TIMEOUT_SECONDS: float = float(os.getenv("LLM_TIMEOUT_SECONDS", "5.0"))
        self.MAX_COMMAND_LENGTH: int = int(os.getenv("MAX_COMMAND_LENGTH", "500"))  # Max chars for transcription

        # File paths and directories
        self.AUDIO_INPUT_DIR: str = os.getenv("AUDIO_INPUT_DIR", "./audio_input")
        self.AUDIO_OUTPUT_DIR: str = os.getenv("AUDIO_OUTPUT_DIR", "./audio_output")
        self.TEMP_DIR: str = os.getenv("TEMP_DIR", "./temp")

        # Robot configuration
        self.DEFAULT_ROBOT_NAME: str = os.getenv("DEFAULT_ROBOT_NAME", "humanoid_robot")
        self.ROBOT_IP: str = os.getenv("ROBOT_IP", "127.0.0.1")
        self.ROBOT_PORT: int = int(os.getenv("ROBOT_PORT", "8080"))

        # Logging configuration
        self.LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
        self.LOG_FILE: str = os.getenv("LOG_FILE", "vla_system.log")


class VLAConfigMeta(type):
    """Metaclass for VLAConfig to allow both class and instance access."""

    def __getattr__(cls, name):
        # Delegate attribute access to the global config instance
        config = _get_config()
        return getattr(config, name)


class VLAConfig(metaclass=VLAConfigMeta):
    """Configuration class for VLA system parameters with both instance and class access."""

    def __init__(self):
        # Instance access
        self._impl = _get_config()
        # Copy all attributes to instance for new usage patterns
        for attr in dir(self._impl):
            if not attr.startswith('_'):
                setattr(self, attr, getattr(self._impl, attr))

    def validate_config(self) -> bool:
        """
        Validate that required configuration values are present.

        Returns:
            bool: True if configuration is valid, False otherwise
        """
        from .security.api_security import security_manager

        issues = []

        if not self.OPENAI_API_KEY:
            issues.append("OPENAI_API_KEY is not set. Whisper and LLM features will not work.")
        else:
            # Validate API key format
            if not security_manager.validate_api_key(self.OPENAI_API_KEY):
                issues.append("OPENAI_API_KEY format appears invalid. Please verify it starts with 'sk-' and has correct length.")

        if not os.path.exists(self.AUDIO_INPUT_DIR):
            try:
                os.makedirs(self.AUDIO_INPUT_DIR, exist_ok=True)
            except Exception as e:
                issues.append(f"Could not create AUDIO_INPUT_DIR: {e}")

        if not os.path.exists(self.AUDIO_OUTPUT_DIR):
            try:
                os.makedirs(self.AUDIO_OUTPUT_DIR, exist_ok=True)
            except Exception as e:
                issues.append(f"Could not create AUDIO_OUTPUT_DIR: {e}")

        if not os.path.exists(self.TEMP_DIR):
            try:
                os.makedirs(self.TEMP_DIR, exist_ok=True)
            except Exception as e:
                issues.append(f"Could not create TEMP_DIR: {e}")

        # Validate environment security
        env_secure = security_manager.validate_environment()
        if not env_secure:
            issues.append("Environment security validation detected potential issues.")

        if issues:
            for issue in issues:
                logging.warning(issue)
            return False

        return True

    def validate_config(self) -> bool:
        """
        Validate that required configuration values are present.

        Returns:
            bool: True if configuration is valid, False otherwise
        """
        from .security.api_security import security_manager

        issues = []

        if not self.OPENAI_API_KEY:
            issues.append("OPENAI_API_KEY is not set. Whisper and LLM features will not work.")
        else:
            # Validate API key format
            if not security_manager.validate_api_key(self.OPENAI_API_KEY):
                issues.append("OPENAI_API_KEY format appears invalid. Please verify it starts with 'sk-' and has correct length.")

        if not os.path.exists(self.AUDIO_INPUT_DIR):
            try:
                os.makedirs(self.AUDIO_INPUT_DIR, exist_ok=True)
            except Exception as e:
                issues.append(f"Could not create AUDIO_INPUT_DIR: {e}")

        if not os.path.exists(self.AUDIO_OUTPUT_DIR):
            try:
                os.makedirs(self.AUDIO_OUTPUT_DIR, exist_ok=True)
            except Exception as e:
                issues.append(f"Could not create AUDIO_OUTPUT_DIR: {e}")

        if not os.path.exists(self.TEMP_DIR):
            try:
                os.makedirs(self.TEMP_DIR, exist_ok=True)
            except Exception as e:
                issues.append(f"Could not create TEMP_DIR: {e}")

        # Validate environment security
        env_secure = security_manager.validate_environment()
        if not env_secure:
            issues.append("Environment security validation detected potential issues.")

        if issues:
            for issue in issues:
                logging.warning(issue)
            return False

        return True

    def get_masked_api_key(self) -> str:
        """Get a masked version of the API key for safe logging."""
        from .security.api_security import security_manager
        return security_manager.mask_api_key(self.OPENAI_API_KEY)

    def get_logger_config(self) -> dict:
        """Get logging configuration dictionary."""
        return {
            'level': getattr(logging, self.LOG_LEVEL.upper()),
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            'handlers': [logging.FileHandler(self.LOG_FILE), logging.StreamHandler()]
        }