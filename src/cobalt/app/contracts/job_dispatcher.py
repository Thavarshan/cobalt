"""Queued job dispatcher contract.

This module implements the queued job dispatcher contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from uuid import UUID

    from cobalt.app.jobs.job import Job


@runtime_checkable
class JobDispatcher(Protocol):
    """Queue a job for asynchronous execution.

    Implementations of this protocol provide these operations.
    """

    async def dispatch(self, job: Job, *, delay: float = 0.0) -> UUID:
        """Queue ``job``, optionally after ``delay`` seconds.

        Args:
            job: Job class or instance to resolve.
            delay: Delay in seconds before the next attempt.

        Returns:
            ``job``, optionally after ``delay`` seconds.
        """
        ...
