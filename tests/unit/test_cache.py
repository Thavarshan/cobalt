"""Unit tests for cache backends and cache integrations."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest

from cobalt.app.ai.cached_chat_model import CachedChatModel
from cobalt.app.ai.factory import LangChainChatModelFactory
from cobalt.app.cache.memory_cache import MemoryCache
from cobalt.app.cache.redis_cache import RedisCache
from cobalt.app.contracts.cache import Cache
from cobalt.app.contracts.chat_model import ChatModel
from cobalt.app.exceptions.invalid_token_error import InvalidTokenError
from cobalt.app.providers.cache import CacheServiceProvider
from cobalt.app.services.model_catalog import ModelCatalog
from cobalt.config import Config
from tests.unit.fakes import (
    RecordingDispatcher,
    build_auth_service,
    build_user_service,
)

if TYPE_CHECKING:
    from redis.asyncio import Redis
    from sqlalchemy.ext.asyncio import AsyncSession


class CountingModel(ChatModel):
    """Chat model double that counts its invocations."""

    def __init__(self) -> None:
        """Start with no recorded completions."""
        self.prompts: list[str] = []

    async def complete(self, prompt: str) -> str:
        """Record ``prompt`` and return a derived response."""
        self.prompts.append(prompt)
        return f"response:{prompt}"


class BrokenCache(Cache):
    """Cache double whose every operation raises."""

    async def get(self, key: str) -> str | None:
        """Raise instead of returning a cached value."""
        message = f"cache unavailable for {key}"
        raise RuntimeError(message)

    async def set(
        self,
        key: str,
        value: str,
        ttl: int | None = None,
    ) -> None:
        """Raise instead of storing ``value``."""
        message = f"cache unavailable for {key}"
        raise RuntimeError(message)

    async def delete(self, *keys: str) -> None:
        """Raise instead of deleting ``keys``."""
        message = f"cache unavailable for {keys}"
        raise RuntimeError(message)


class FakeRedisClient:
    """Minimal async Redis double recording its commands."""

    def __init__(self) -> None:
        """Start with an empty in-memory store."""
        self.store: dict[str, str] = {}
        self.expiries: dict[str, int | None] = {}

    async def get(self, key: str) -> bytes | None:
        """Return the stored bytes for ``key``, if any."""
        value = self.store.get(key)
        return None if value is None else value.encode()

    async def set(
        self,
        key: str,
        value: str,
        ex: int | None = None,
    ) -> None:
        """Store ``value`` under ``key`` with its expiry."""
        self.store[key] = value
        self.expiries[key] = ex

    async def delete(self, *keys: str) -> None:
        """Remove every key from ``keys`` that exists."""
        for key in keys:
            self.store.pop(key, None)


async def test_memory_cache_roundtrip_and_delete() -> None:
    """Store, read, and delete values in the memory cache."""
    cache = MemoryCache()

    await cache.set("key", "value")
    assert await cache.get("key") == "value"

    await cache.delete("key")
    assert await cache.get("key") is None


async def test_memory_cache_expires_entries_by_ttl() -> None:
    """Drop entries once their TTL has elapsed."""
    now = [100.0]
    cache = MemoryCache(clock=lambda: now[0])

    await cache.set("key", "value", ttl=10)
    now[0] = 109.0
    assert await cache.get("key") == "value"

    now[0] = 111.0
    assert await cache.get("key") is None


async def test_memory_cache_keeps_entries_without_ttl() -> None:
    """Keep entries without a TTL indefinitely."""
    now = [0.0]
    cache = MemoryCache(clock=lambda: now[0])

    await cache.set("key", "value")
    now[0] = 1_000_000.0

    assert await cache.get("key") == "value"


async def test_redis_cache_prefixes_keys_and_decodes() -> None:
    """Namespace keys and decode byte responses from Redis."""
    client = FakeRedisClient()
    cache = RedisCache(cast("Redis", client), prefix="test")

    await cache.set("key", "value", ttl=30)
    raw = await client.get("test:key")

    assert raw == b"value"
    assert client.expiries["test:key"] == 30
    assert await cache.get("key") == "value"

    await cache.delete("key")
    assert client.store == {}


async def test_cached_chat_model_serves_repeated_prompts() -> None:
    """Complete repeated prompts from the cache only once."""
    inner = CountingModel()
    model = CachedChatModel(inner, MemoryCache(), "gpt-4o-mini")

    assert await model.complete("hello") == "response:hello"
    assert await model.complete("hello") == "response:hello"
    assert await model.complete("other") == "response:other"
    assert inner.prompts == ["hello", "other"]


async def test_cached_chat_model_fails_open_without_cache() -> None:
    """Fall back to the inner model when the cache is broken."""
    inner = CountingModel()
    model = CachedChatModel(inner, BrokenCache(), "gpt-4o-mini")

    assert await model.complete("hello") == "response:hello"
    assert inner.prompts == ["hello"]


def test_factory_wraps_models_when_cache_configured() -> None:
    """Wrap created models in the caching decorator."""
    config = Config(
        {
            "ai": {"openai": {"api_key": "test-key"}},
            "models": {
                "default": "gpt-4o-mini",
                "catalog": [{"id": "gpt-4o-mini"}],
            },
        },
    )
    factory = LangChainChatModelFactory(
        config,
        ModelCatalog(config),
        cache=MemoryCache(),
    )

    assert isinstance(factory.create(), CachedChatModel)


async def test_cache_provider_selects_memory() -> None:
    """Provide the memory backend when configured."""
    provider = CacheServiceProvider()
    config = Config({"cache": {"default": "memory"}})
    agen = provider.cache(config)

    cache = await anext(agen)
    try:
        assert isinstance(cache, MemoryCache)
    finally:
        await agen.aclose()


async def test_cache_provider_selects_redis() -> None:
    """Provide the Redis backend when configured."""
    provider = CacheServiceProvider()
    config = Config(
        {
            "cache": {
                "default": "redis",
                "redis": {"url": "redis://127.0.0.1:6379/0"},
            },
        },
    )
    agen = provider.cache(config)

    cache = await anext(agen)
    try:
        assert isinstance(cache, RedisCache)
    finally:
        await agen.aclose()


async def test_user_resolution_is_cached(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Resolve a token's user from cache after the first lookup."""
    cache = MemoryCache()
    auth = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    first = await auth.user_from_token(result.token)
    second = await auth.user_from_token(result.token)

    assert first.id == second.id == result.user.id
    assert await cache.get(f"user:{result.user.id}") is not None


async def test_user_resolution_fails_open_without_cache_backend(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Resolve users from the database when the cache is broken."""
    auth = build_auth_service(
        session,
        jwt_config,
        dispatcher,
        cache=BrokenCache(),
    )
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    user = await auth.user_from_token(result.token)

    assert user.id == result.user.id


async def test_malformed_cached_snapshot_falls_back_to_database(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Ignore a malformed cached snapshot and load the user."""
    cache = MemoryCache()
    auth = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    await cache.set(f"user:{result.user.id}", "not-json")

    user = await auth.user_from_token(result.token)

    assert user.id == result.user.id
    assert user.email == "ada@example.com"


async def test_user_update_invalidates_cached_snapshot(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Drop the cached snapshot when the user changes."""
    cache = MemoryCache()
    auth = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    users = build_user_service(session, dispatcher, cache=cache)
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    await auth.user_from_token(result.token)

    updated = await users.update(result.user.id, name="Grace")
    resolved = await auth.user_from_token(result.token)

    assert updated.name == "Grace"
    assert resolved.name == "Grace"


async def test_revoked_tokens_are_rejected_after_caching(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a cached user's token once tokens are revoked."""
    cache = MemoryCache()
    auth = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    result = await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    user = await auth.user_from_token(result.token)

    await auth.logout(user)

    with pytest.raises(InvalidTokenError):
        await auth.user_from_token(result.token)
