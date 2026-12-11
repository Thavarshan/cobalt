"""Cache service provider.

This module implements the cache service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false, reportUnknownMemberType=false

from __future__ import annotations

from collections.abc import AsyncGenerator  # noqa: TC003 - Dishka reads it

from dishka import Provider, Scope, provide
from redis.asyncio import Redis

from cobalt.app.cache.memory_cache import MemoryCache
from cobalt.app.cache.redis_cache import RedisCache
from cobalt.app.contracts.cache import Cache  # noqa: TC001 - Dishka reads it
from cobalt.config import Config  # noqa: TC001 - Dishka reads it


class CacheServiceProvider(Provider):
    """Bind the configured cache backend.

    The configured cache backend is bound.
    """

    @provide(scope=Scope.APP)
    async def cache(
        self,
        config: Config,
    ) -> AsyncGenerator[Cache, None]:
        """Provide the configured cache backend.

        Args:
            config: Application configuration.

        Yields:
            The configured cache backend, closed on shutdown.
        """
        prefix = config.get_str("cache.prefix", "cobalt")
        if config.get_str("cache.default", "redis").lower() == "memory":
            yield MemoryCache()
            return

        client = Redis.from_url(
            config.get_str(
                "cache.redis.url",
                "redis://127.0.0.1:6379/0",
            ),
            decode_responses=True,
            socket_connect_timeout=0.5,
            socket_timeout=0.5,
        )
        try:
            yield RedisCache(client, prefix=prefix)
        finally:
            await client.aclose()
