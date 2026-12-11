"""Explicit garbage collection helpers.

CPython's generational collector handles most cycles automatically. These
helpers cover the remaining cases where explicit collection pays off:
tuning thresholds and freezing long-lived startup objects in web processes,
and periodically sweeping cycles accumulated by long-running workers
(exception tracebacks, job payloads) without blocking the event loop.
"""

from __future__ import annotations

import asyncio
import gc
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cobalt.config import Config


def configure_garbage(config: Config) -> None:
    """Tune thresholds and freeze startup objects from ``gc`` configuration.

    Args:
        config: Application configuration.
    """
    if not config.get_bool("gc.enabled", default=True):
        return
    tune_garbage(
        thresholds=(
            config.get_int("gc.threshold0", 700),
            config.get_int("gc.threshold1", 10),
            config.get_int("gc.threshold2", 10),
        ),
    )
    if config.get_bool("gc.freeze_on_start", default=True):
        freeze_garbage()


def tune_garbage(thresholds: tuple[int, int, int] = (700, 10, 10)) -> None:
    """Set the generational collection thresholds.

    Args:
        thresholds: Generational collection thresholds.
    """
    gc.set_threshold(*thresholds)


def freeze_garbage() -> None:
    """Exclude currently tracked objects from future collections.

    Freezing after startup keeps long-lived objects (routes, providers,
    container graph) out of every future collection scan.
    """
    gc.freeze()


def collect_garbage(generation: int = 2) -> int:
    """Run a collection and return the number of objects collected.

    Args:
        generation: Generation.

    Returns:
        A collection and return the number of objects collected.
    """
    return gc.collect(generation)


async def collect_garbage_async(generation: int = 2) -> int:
    """Run a collection off the event loop and return its count.

    Args:
        generation: Generation.

    Returns:
        A collection off the event loop and return its count.
    """
    return await asyncio.to_thread(collect_garbage, generation)
