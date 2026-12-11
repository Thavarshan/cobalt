"""Integration tests for the Redis-backed cache."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING
from uuid import uuid4

from redis.asyncio import Redis

from cobalt.app.cache.redis_cache import RedisCache
from cobalt.app.contracts.cache import Cache

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from fastapi import FastAPI


@asynccontextmanager
async def _redis() -> AsyncIterator[Redis]:
    """Yield a Redis client for the configured scratch database.

    Yields:
        Connected client, closed on exit.
    """
    url = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/15")
    client = Redis.from_url(url)
    try:
        yield client
    finally:
        await client.aclose()


async def test_redis_cache_roundtrip() -> None:
    """Store, read, and delete values in a real Redis."""
    async with _redis() as client:
        cache = RedisCache(client, prefix=f"test-{uuid4()}")

        await cache.set("greeting", "hello", ttl=60)

        assert await cache.get("greeting") == "hello"

        await cache.delete("greeting")
        assert await cache.get("greeting") is None


async def test_redis_cache_prefixes_are_isolated() -> None:
    """Keep identically named keys separate across prefixes."""
    async with _redis() as client:
        first = RedisCache(client, prefix=f"one-{uuid4()}")
        second = RedisCache(client, prefix=f"two-{uuid4()}")

        await first.set("key", "first")
        await second.set("key", "second")

        assert await first.get("key") == "first"
        assert await second.get("key") == "second"


async def test_container_provides_working_cache(
    application: FastAPI,
) -> None:
    """Resolve the configured cache from the app container.

    Args:
        application: Test application with a real container.
    """
    cache: Cache = await application.state.container.get(Cache)
    key = f"integration:{uuid4()}"

    await cache.set(key, "value", ttl=60)
    try:
        assert await cache.get(key) == "value"
    finally:
        await cache.delete(key)
