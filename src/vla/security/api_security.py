"""
API Security utilities for VLA system.

This module provides utilities for secure API key management and communication.
"""
import os
import secrets
import hashlib
from typing import Optional
import logging
from ..config import VLAConfig


class APISecurityManager:
    """Manages security aspects of API communications."""

    def __init__(self):
        self.config = VLAConfig()
        self.logger = logging.getLogger(self.__class__.__name__)

    def validate_api_key(self, api_key: str) -> bool:
        """
        Validate an API key format.

        Args:
            api_key: The API key to validate

        Returns:
            True if valid format, False otherwise
        """
        if not api_key:
            return False

        # Basic format check for OpenAI API keys (sk- prefix and length)
        if api_key.startswith("sk-") and len(api_key) >= 40:
            return True

        self.logger.warning("Invalid API key format detected")
        return False

    def mask_api_key(self, api_key: str, visible_chars: int = 4) -> str:
        """
        Mask an API key for safe logging.

        Args:
            api_key: The API key to mask
            visible_chars: Number of characters to show at the end

        Returns:
            Masked API key
        """
        if not api_key:
            return "****"

        if len(api_key) <= visible_chars:
            return "*" * len(api_key)

        masked = "*" * (len(api_key) - visible_chars) + api_key[-visible_chars:]
        return masked

    def secure_compare(self, a: str, b: str) -> bool:
        """
        Compare two strings in constant time to prevent timing attacks.

        Args:
            a: First string to compare
            b: Second string to compare

        Returns:
            True if equal, False otherwise
        """
        return secrets.compare_digest(a, b)

    def generate_secure_token(self, length: int = 32) -> str:
        """
        Generate a cryptographically secure token.

        Args:
            length: Length of the token in bytes (default 32)

        Returns:
            Secure random token
        """
        return secrets.token_urlsafe(length)

    def hash_sensitive_data(self, data: str, salt: Optional[str] = None) -> str:
        """
        Hash sensitive data with optional salt.

        Args:
            data: Data to hash
            salt: Optional salt string

        Returns:
            SHA-256 hash of the data
        """
        if salt:
            data_to_hash = data + salt
        else:
            data_to_hash = data

        return hashlib.sha256(data_to_hash.encode()).hexdigest()

    def validate_environment(self) -> bool:
        """
        Validate the security of the runtime environment.

        Returns:
            True if environment is secure, False otherwise
        """
        issues = []

        # Check if running in a potentially insecure environment
        if os.getenv('PYTHONPATH') and '../' in os.getenv('PYTHONPATH', ''):
            issues.append("PYTHONPATH includes parent directories")

        # Check for debug-related environment variables
        if os.getenv('DEBUG', '').lower() in ('true', '1', 'yes'):
            self.logger.warning("Debug mode is enabled - this may expose sensitive information")

        # Check for development-related environment variables
        if os.getenv('FLASK_ENV') == 'development':
            self.logger.warning("Flask development mode detected - ensure this is intentional")

        if issues:
            for issue in issues:
                self.logger.warning(f"Environment security issue: {issue}")
            return False

        return True

    def sanitize_user_input(self, user_input: str) -> str:
        """
        Sanitize user input to prevent injection attacks.

        Args:
            user_input: Input string to sanitize

        Returns:
            Sanitized input string
        """
        # Remove potentially dangerous characters/sequences
        sanitized = user_input.replace('\0', '')  # Null bytes
        sanitized = sanitized.replace('..', '')   # Path traversal
        sanitized = sanitized.replace('\n', ' ')  # Newlines
        sanitized = sanitized.replace('\r', ' ')  # Carriage returns
        sanitized = sanitized.replace('\t', ' ')  # Tabs

        # Additional sanitization can be added as needed
        return sanitized.strip()


# Global security manager instance
security_manager = APISecurityManager()