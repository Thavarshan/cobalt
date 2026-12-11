"""Tests for concurrency and parallelism helpers."""

import asyncio

from cobalt.app.support.concurrency import concurrent_map
from cobalt.app.support.parallel import parallel_map


def square(value: int) -> int:
    """Return the square of ``value``."""
    return value * value


async def double(value: int) -> int:
    """Return twice ``value`` after yielding."""
    await asyncio.sleep(0)
    return value * 2


async def test_parallel_map_runs_in_processes() -> None:
    """Apply a function in a separate process."""
    assert await parallel_map(square, [1, 2, 3], max_workers=1) == [1, 4, 9]


async def test_parallel_map_handles_empty_input() -> None:
    """Return an empty list without creating a pool."""
    assert await parallel_map(square, []) == []


async def test_concurrent_map_limits_concurrency() -> None:
    """Apply an async function with a concurrency limit."""
    assert await concurrent_map(double, [1, 2, 3], limit=1) == [2, 4, 6]


async def test_concurrent_map_handles_empty_input() -> None:
    """Return an empty list without creating tasks."""
    assert await concurrent_map(double, []) == []
