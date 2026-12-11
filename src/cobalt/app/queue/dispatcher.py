"""Queue-backed job dispatcher.

This module implements the queue-backed job dispatcher.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from cobalt.app.contracts.job_dispatcher import JobDispatcher

if TYPE_CHECKING:
    from uuid import UUID

    from cobalt.app.jobs.job import Job
    from cobalt.app.queue.job_repository import JobRepository

logger = structlog.get_logger(__name__)


class QueueDispatcher(JobDispatcher):
    """Persist dispatched jobs through the current transaction.

    Attributes:
        _jobs: Jobs to dispatch.
    """

    def __init__(self, jobs: JobRepository) -> None:
        """Store the job repository.

        Args:
            jobs: Jobs to dispatch.
        """
        self._jobs = jobs

    async def dispatch(self, job: Job, *, delay: float = 0.0) -> UUID:
        """Queue ``job`` for a worker.

        Args:
            job: Job class or instance to resolve.
            delay: Delay in seconds before the next attempt.

        Returns:
            ``job`` for a worker.
        """
        job_id = await self._jobs.push(job, delay=delay)
        logger.info(
            "job_dispatched",
            job=type(job).__name__,
            queue=job.queue,
            job_id=str(job_id),
            delay=delay,
        )
        return job_id
