# Caching

Caching stores expensive or repeated results behind a small string
contract. Cobalt uses it for two things today: resolved users and AI chat
completions.

## Contract

```python
class Cache(Protocol):
    async def get(self, key: str) -> str | None: ...
    async def set(
        self, key: str, value: str, ttl: int | None = None
    ) -> None: ...
    async def delete(self, *keys: str) -> None: ...
```

Values are strings. Callers serialize structured data themselves, usually
with `json.dumps` / `json.loads`.

## Backends

`CacheServiceProvider` selects the backend from `cache.default`:

| Value | Backend | Scope |
| --- | --- | --- |
| `memory` | `MemoryCache` | One process |
| anything else | `RedisCache` | Shared by every process |

Configuration:

```yaml
default: "${CACHE_DRIVER:-redis}"
prefix: cobalt
user_ttl: 60
ai_ttl: 3600
redis:
  url: "${REDIS_URL:-redis://127.0.0.1:6379/0}"
```

`RedisCache` uses `decode_responses=True` and prepends the configured
`cache.prefix` (default `cobalt:`) to every key. The Redis client has a
0.5-second connect and socket timeout, so an unavailable cache fails
quickly instead of hanging a request.

`MemoryCache` is an in-process dictionary with monotonic-clock TTLs. It is
unbounded and does not evict entries early; use it for development and
tests, or for short-lived processes.

## Fail-open behaviour

Every cache integration treats the cache as an optimization:

- A read failure is logged and treated as a miss.
- A write failure is logged and ignored.
- A delete failure is logged and ignored.

A broken cache must not break the calling operation. The trade-off is that
invalidation is best-effort; see the token-revocation caveat in
[Known limitations](../reference/limitations.md).

## User cache

`AuthService` caches resolved users for `cache.user_ttl` seconds under:

```text
user:<user_id>
```

The snapshot includes `id`, `name`, `email`, `password`, `token_version`,
`created_at`, and `updated_at`. Authentication checks the token version
against the snapshot before accepting the token.

`UserService` evicts the key on update, delete, and token revocation:

```python
async def _invalidate(self, user_id: int) -> None:
    await self.cache.delete(user_cache_key(user_id))
```

The key builder lives in `app/cache/keys.py` so readers and invalidators
cannot drift.

## AI response cache

`LangChainChatModelFactory` wraps a chat model in `CachedChatModel` when a
cache is available. The key is:

```text
chat:<model_id>:<sha256(prompt)>
```

Identical prompts on the same model are served from the cache for
`cache.ai_ttl` seconds without a provider call. The key is global: it does
not include the user, temperature, base URL, or provider. See
[AI workflows](ai-workflows.md).

## Using the cache

```python
import json

from cobalt.app.contracts.cache import Cache


class SearchService:
    def __init__(self, cache: Cache) -> None:
        self.cache = cache

    async def find(self, query: str) -> list[str]:
        key = f"search:{query.lower()}"
        cached = await self.cache.get(key)
        if cached is not None:
            return json.loads(cached)

        results = await self._search(query)
        await self.cache.set(key, json.dumps(results), ttl=300)
        return results
```

Remember that `get` can raise if you use a backend directly; the built-in
services wrap calls in `try`/`except` and log failures.

## Adding a backend

1. Implement the `Cache` protocol.
2. Bind it in `CacheServiceProvider`, or replace the provider in tests.
3. Keep failures fast and explicit; callers assume caching is optional.

The application-scoped cache is closed by the provider generator when the
container shuts down.
