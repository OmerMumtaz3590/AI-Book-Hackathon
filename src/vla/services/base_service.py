"""
Base service for VLA system.

This module provides a base class for all VLA services.
"""
from abc import ABC, abstractmethod
from typing import Any, Optional
import logging
from ..config import VLAConfig


class BaseService(ABC):
    """
    Base class for all VLA services.

    Provides common functionality and configuration for services.
    """

    def __init__(self):
        self.config = VLAConfig()
        self.logger = self._setup_logger()

    def _setup_logger(self) -> logging.Logger:
        """Set up logging for the service."""
        logger = logging.getLogger(self.__class__.__name__)
        logger.setLevel(logging.INFO)

        # Create console handler
        handler = logging.StreamHandler()
        handler.setLevel(logging.INFO)

        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)

        # Add handler to logger
        logger.addHandler(handler)

        return logger

    @abstractmethod
    async def execute(self, *args, **kwargs) -> Any:
        """
        Execute the service operation.

        Args:
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Result of the operation
        """
        pass

    def validate_config(self) -> bool:
        """Validate that the service configuration is correct."""
        return self.config.validate_config()