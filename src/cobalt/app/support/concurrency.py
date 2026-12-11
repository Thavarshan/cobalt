"""Asynchronous concurrency helpers."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Iterable


async def concurrent_map[T, R](
    function: Callable[[T], Awaitable[R]],
    items: Iterable[T],
    *,
    limit: int | None = None,
) -> list[R]:
    """Apply an async ``function`` to ``items`` with bounded concurrency."""
    values = list(items)
    if not values:
        return []

    semaphore = asyncio.Semaphore(max(limit or len(values), 1))

    async def run(item: T) -> R:
        async with semaphore:
            return await function(item)

    return list(await asyncio.gather(*(run(item) for item in values)))
