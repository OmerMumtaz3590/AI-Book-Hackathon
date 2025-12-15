"""
Logging utilities for VLA system.

This module provides logging configuration and utilities for the VLA system.
"""
import logging
import sys
from typing import Optional
from ..config import VLAConfig


def setup_logging(name: Optional[str] = None) -> logging.Logger:
    """
    Set up logging for the VLA system.

    Args:
        name: Name for the logger (defaults to 'vla' if not provided)

    Returns:
        Configured logger instance
    """
    logger_name = name or 'vla'
    logger = logging.getLogger(logger_name)

    # Prevent adding multiple handlers if logger already exists
    if logger.handlers:
        return logger

    # Set the logging level
    logger.setLevel(getattr(logging, VLAConfig.LOG_LEVEL.upper()))

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Create file handler
    file_handler = logging.FileHandler(VLAConfig.LOG_FILE)
    file_handler.setLevel(getattr(logging, VLAConfig.LOG_LEVEL.upper()))
    file_handler.setFormatter(formatter)

    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, VLAConfig.LOG_LEVEL.upper()))
    console_handler.setFormatter(formatter)

    # Add handlers to logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Get a configured logger instance.

    Args:
        name: Name for the logger

    Returns:
        Logger instance
    """
    return setup_logging(name)