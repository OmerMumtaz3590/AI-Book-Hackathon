"""
Caching utilities for VLA system.

This module provides caching mechanisms to optimize API calls and improve performance.
"""
import asyncio
import hashlib
import json
from typing import Any, Optional, Dict
from datetime import datetime, timedelta
from dataclasses import dataclass
import weakref


@dataclass
class CacheEntry:
    """Represents a cached value with metadata."""
    value: Any
    created_at: datetime
    ttl: timedelta  # Time-to-live

    def is_expired(self) -> bool:
        """Check if the cache entry has expired."""
        return datetime.now() > (self.created_at + self.ttl)


class SimpleCache:
    """Simple in-memory cache for the VLA system."""

    def __init__(self, default_ttl: timedelta = timedelta(minutes=10)):
        self._cache: Dict[str, CacheEntry] = {}
        self._default_ttl = default_ttl
        self._lock = asyncio.Lock()  # For thread safety in async context

    async def get(self, key: str) -> Optional[Any]:
        """Get a value from the cache."""
        async with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                if entry.is_expired():
                    del self._cache[key]
                    return None
                return entry.value
            return None

    async def set(self, key: str, value: Any, ttl: Optional[timedelta] = None) -> None:
        """Set a value in the cache."""
        async with self._lock:
            ttl = ttl or self._default_ttl
            entry = CacheEntry(
                value=value,
                created_at=datetime.now(),
                ttl=ttl
            )
            self._cache[key] = entry

    async def delete(self, key: str) -> bool:
        """Delete a key from the cache."""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    async def clear_expired(self) -> int:
        """Clear expired entries and return count of cleared entries."""
        async with self._lock:
            initial_count = len(self._cache)
            keys_to_delete = []
            now = datetime.now()

            for key, entry in self._cache.items():
                if now > (entry.created_at + entry.ttl):
                    keys_to_delete.append(key)

            for key in keys_to_delete:
                del self._cache[key]

            return initial_count - len(self._cache)

    async def clear_all(self) -> None:
        """Clear all entries from the cache."""
        async with self._lock:
            self._cache.clear()


class WhisperCache:
    """Cache specifically for Whisper API results."""

    def __init__(self):
        self._cache = SimpleCache(default_ttl=timedelta(hours=24))  # Audio transcriptions don't change

    def _generate_key(self, audio_path: str, language: Optional[str] = None) -> str:
        """Generate a unique key for caching Whisper results."""
        # Create a hash of the file content and parameters
        try:
            with open(audio_path, 'rb') as f:
                file_hash = hashlib.md5(f.read()).hexdigest()
        except FileNotFoundError:
            # For testing purposes, use a hash of the path if file doesn't exist
            file_hash = hashlib.md5(audio_path.encode()).hexdigest()

        params = f"{audio_path}_{language or 'none'}"
        combined = f"{file_hash}_{params}"
        return hashlib.sha256(combined.encode()).hexdigest()

    async def get_cached_result(self, audio_path: str, language: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get cached Whisper result if available."""
        key = self._generate_key(audio_path, language)
        return await self._cache.get(key)

    async def cache_result(self, audio_path: str, language: Optional[str], result: Dict[str, Any]) -> None:
        """Cache a Whisper API result."""
        key = self._generate_key(audio_path, language)
        await self._cache.set(key, result)


class PlanningCache:
    """Cache for cognitive planning results."""

    def __init__(self):
        self._cache = SimpleCache(default_ttl=timedelta(minutes=30))  # Plans might become outdated

    def _generate_key(self, command: str, robot_capabilities: Optional[list] = None) -> str:
        """Generate a unique key for caching planning results."""
        capabilities_str = json.dumps(robot_capabilities or [], sort_keys=True)
        combined = f"{command}_{capabilities_str}"
        return hashlib.sha256(combined.encode()).hexdigest()

    async def get_cached_plan(self, command: str, robot_capabilities: Optional[list] = None) -> Optional[Dict[str, Any]]:
        """Get cached cognitive plan if available."""
        key = self._generate_key(command, robot_capabilities)
        return await self._cache.get(key)

    async def cache_plan(self, command: str, robot_capabilities: Optional[list], plan: Dict[str, Any]) -> None:
        """Cache a cognitive planning result."""
        key = self._generate_key(command, robot_capabilities)
        await self._cache.set(key, plan)


# Global cache instances
whisper_cache = WhisperCache()
planning_cache = PlanningCache()