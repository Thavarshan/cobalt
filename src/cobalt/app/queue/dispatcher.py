"""Queue-backed job dispatcher."""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    from uuid import UUID

    from cobalt.app.jobs.job import Job
    from cobalt.app.queue.job_repository import JobRepository

logger = structlog.get_logger(__name__)


class QueueDispatcher:
    """Persist dispatched jobs through the current transaction."""

    def __init__(self, jobs: JobRepository) -> None:
        """Store the job repository."""
        self._jobs = jobs

    async def dispatch(self, job: Job, *, delay: float = 0.0) -> UUID:
        """Queue ``job`` for a worker."""
        job_id = await self._jobs.push(job, delay=delay)
        logger.info(
            "job_dispatched",
            job=type(job).__name__,
            queue=job.queue,
            job_id=str(job_id),
            delay=delay,
        )
        return job_id
