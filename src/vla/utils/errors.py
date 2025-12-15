"""
Error handling utilities for VLA system.

This module defines custom exceptions and error handling patterns for the VLA system.
"""


class VLAError(Exception):
    """Base exception for VLA system errors."""

    def __init__(self, message: str, error_code: str = "VLA_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)

    def __str__(self):
        return f"[{self.error_code}] {self.message}"


class VoiceProcessingError(VLAError):
    """Exception raised for errors in voice processing."""

    def __init__(self, message: str):
        super().__init__(message, "VOICE_PROCESSING_ERROR")


class PlanningError(VLAError):
    """Exception raised for errors in cognitive planning."""

    def __init__(self, message: str):
        super().__init__(message, "PLANNING_ERROR")


class ExecutionError(VLAError):
    """Exception raised for errors in action execution."""

    def __init__(self, message: str):
        super().__init__(message, "EXECUTION_ERROR")


class RobotConnectionError(VLAError):
    """Exception raised for errors in robot communication."""

    def __init__(self, message: str):
        super().__init__(message, "ROBOT_CONNECTION_ERROR")


class InvalidInputError(VLAError):
    """Exception raised for invalid input data."""

    def __init__(self, message: str):
        super().__init__(message, "INVALID_INPUT")


class ResourceNotFoundError(VLAError):
    """Exception raised when a requested resource is not found."""

    def __init__(self, message: str):
        super().__init__(message, "RESOURCE_NOT_FOUND")


class ConfigurationError(VLAError):
    """Exception raised for configuration-related errors."""

    def __init__(self, message: str):
        super().__init__(message, "CONFIG_ERROR")


def handle_error(error: Exception, logger=None, reraise: bool = True):
    """
    Generic error handler for the VLA system.

    Args:
        error: The exception to handle
        logger: Optional logger to log the error
        reraise: Whether to re-raise the exception after handling

    Returns:
        None, or the exception if not re-raising
    """
    if logger:
        logger.error(f"Error occurred: {str(error)}", exc_info=True)
    else:
        print(f"Error occurred: {str(error)}")

    if reraise:
        raise error

    return error