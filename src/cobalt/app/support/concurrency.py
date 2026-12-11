"""Asynchronous concurrency helpers.

This module implements the asynchronous concurrency helpers.
"""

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
    """Apply an async ``function`` to ``items`` with bounded concurrency.

    Args:
        function: Async callable applied to each item.
        items: Items to process concurrently.
        limit: Maximum number of items processed at once, or
            unbounded when ``None``.

    Returns:
        Results in the same order as ``items``.
    """
    values = list(items)
    if not values:
        return []

    semaphore = asyncio.Semaphore(max(limit or len(values), 1))

    async def _run_item(item: T) -> R:
        """Apply ``function`` to one item under the semaphore."""
        async with semaphore:
            return await function(item)

    return list(await asyncio.gather(*(_run_item(i) for i in values)))
