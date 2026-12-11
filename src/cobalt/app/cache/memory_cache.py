"""In-process memory cache.

This module implements the in-process memory cache used when
no shared cache backend is configured.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from cobalt.app.contracts.cache import Cache

if TYPE_CHECKING:
    from collections.abc import Callable


class MemoryCache(Cache):
    """Store values in a process-local dictionary with TTLs.

    Attributes:
        _entries: Stored values with their expiry timestamps.
        _clock: Monotonic clock used to evaluate TTL expiry.
    """

    def __init__(
        self,
        clock: Callable[[], float] | None = None,
    ) -> None:
        """Create an empty cache using ``clock`` for TTL expiry.

        Args:
            clock: Monotonic time source, or the system one.
        """
        self._entries: dict[str, tuple[str, float | None]] = {}
        self._clock = clock if clock is not None else time.monotonic

    async def get(self, key: str) -> str | None:
        """Return the value stored under ``key``, if unexpired.

        Args:
            key: Cache key to look up.

        Returns:
            The stored value, or ``None`` on a miss or expiry.
        """
        entry = self._entries.get(key)
        if entry is None:
            return None
        value, expires_at = entry
        if expires_at is not None and expires_at <= self._clock():
            del self._entries[key]
            return None
        return value

    async def set(
        self,
        key: str,
        value: str,
        ttl: int | None = None,
    ) -> None:
        """Store ``value`` under ``key`` with an optional lifetime.

        Args:
            key: Cache key to store the value under.
            value: Serialized value to store.
            ttl: Lifetime in seconds, or ``None`` for no expiry.
        """
        expires_at = None if ttl is None else self._clock() + ttl
        self._entries[key] = (value, expires_at)

    async def delete(self, *keys: str) -> None:
        """Remove ``keys`` from the cache.

        Args:
            keys: Cache keys to remove. Missing keys are ignored.
        """
        for key in keys:
            self._entries.pop(key, None)
