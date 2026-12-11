"""Cache contract.

This module implements the cache contract.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class Cache(Protocol):
    """Store short-lived string values shared across requests.

    Implementations of this protocol provide these operations.
    Cache failures must never break the calling operation: web
    and AI integrations fail open to their backing stores.
    """

    async def get(self, key: str) -> str | None:
        """Return the value stored under ``key``, if any.

        Args:
            key: Cache key to look up.

        Returns:
            The stored value, or ``None`` on a miss or expiry.
        """
        ...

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
            ttl: Lifetime in seconds, or ``None`` to keep the
                value until it is deleted explicitly.
        """
        ...

    async def delete(self, *keys: str) -> None:
        """Remove ``keys`` from the cache.

        Args:
            keys: Cache keys to remove. Missing keys are ignored.
        """
        ...
