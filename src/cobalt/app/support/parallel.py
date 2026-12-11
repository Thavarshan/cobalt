"""Process-based parallelism helpers.

This module implements the process-based parallelism helpers.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ProcessPoolExecutor
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable


async def parallel_map[T, R](
    function: Callable[[T], R],
    items: Iterable[T],
    *,
    max_workers: int | None = None,
) -> list[R]:
    """Apply ``function`` to ``items`` in separate processes.

    Args:
        function: Callable to invoke.
        items: Items to process.
        max_workers: Max workers.

    Returns:
        ``function`` to ``items`` in separate processes.
    """
    values = list(items)
    if not values:
        return []
    return await asyncio.to_thread(_run, function, values, max_workers)


def _run[T, R](
    function: Callable[[T], R],
    values: list[T],
    max_workers: int | None,
) -> list[R]:
    """Run the process pool in a worker thread."""
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        return list(executor.map(function, values))
