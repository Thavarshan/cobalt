"""Queued job dispatcher contract."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from uuid import UUID

    from cobalt.app.jobs.job import Job


@runtime_checkable
class JobDispatcher(Protocol):
    """Queue a job for asynchronous execution."""

    async def dispatch(self, job: Job, *, delay: float = 0.0) -> UUID:
        """Queue ``job``, optionally after ``delay`` seconds."""
