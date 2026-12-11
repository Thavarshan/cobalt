"""Redis-backed cache.

This module implements the shared cache backed by Redis, so
cached values survive process restarts and are visible to
every worker and web process.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.cache import Cache

if TYPE_CHECKING:
    from redis.asyncio import Redis


class RedisCache(Cache):
    """Store values in Redis under a shared key prefix.

    Attributes:
        _client: Async Redis client holding the values.
        _prefix: Namespace prepended to every cache key.
    """

    def __init__(
        self,
        client: Redis,
        prefix: str = "cobalt",
    ) -> None:
        """Store the Redis ``client`` and key ``prefix``.

        Args:
            client: Connected async Redis client.
            prefix: Namespace prepended to every cache key.
        """
        self._client = client
        self._prefix = prefix

    async def get(self, key: str) -> str | None:
        """Return the value stored under ``key``, if any.

        Args:
            key: Cache key to look up.

        Returns:
            The stored value, or ``None`` on a miss or expiry.
        """
        value = await self._client.get(self._key(key))
        if isinstance(value, bytes):
            return value.decode()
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
            ttl: Lifetime in seconds, or ``None`` to keep the
                value until it is deleted explicitly.
        """
        await self._client.set(self._key(key), value, ex=ttl)

    async def delete(self, *keys: str) -> None:
        """Remove ``keys`` from the cache.

        Args:
            keys: Cache keys to remove. Missing keys are ignored.
        """
        if keys:
            await self._client.delete(
                *(self._key(key) for key in keys),
            )

    def _key(self, key: str) -> str:
        """Return ``key`` namespaced under the configured prefix.

        Args:
            key: Unprefixed cache key.

        Returns:
            The fully namespaced Redis key.
        """
        return f"{self._prefix}:{key}"
