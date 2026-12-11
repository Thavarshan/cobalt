"""Asynchronous queue worker.

This module implements the asynchronous queue worker.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING
from uuid import uuid4

import structlog

from cobalt.app.jobs.registry import resolve_job
from cobalt.app.queue.job_resolver import JobResolver
from cobalt.app.support.garbage import collect_garbage_async

if TYPE_CHECKING:
    from dishka import AsyncContainer

    from cobalt.app.queue.database_queue import DatabaseQueue
    from cobalt.app.queue.job_snapshot import JobSnapshot

logger = structlog.get_logger(__name__)


class QueueWorker:
    """Consume queued jobs with a configurable concurrency.

    Attributes:
        _queue: Name of the queue.
        _container: Dishka container.
        concurrency: Maximum number of concurrent executions.
        _poll_interval: Poll interval.
        gc_every_jobs: Gc every jobs.
    """

    def __init__(
        self,
        queue: DatabaseQueue,
        container: AsyncContainer,
        *,
        concurrency: int = 4,
        poll_interval: float = 0.5,
        gc_every_jobs: int = 100,
    ) -> None:
        """Store the queue, container and worker settings.

        Args:
            queue: Name of the queue.
            container: Dishka container.
            concurrency: Maximum number of concurrent executions.
            poll_interval: Poll interval.
            gc_every_jobs: Gc every jobs.
        """
        self._queue = queue
        self._container = container
        self._concurrency = max(concurrency, 1)
        self._poll_interval = poll_interval
        self._gc_every_jobs = max(gc_every_jobs, 1)
        self._jobs_processed = 0
        self._worker_id = uuid4().hex

    async def work(
        self,
        *,
        queue: str | None = None,
        concurrency: int | None = None,
        once: bool = False,
    ) -> None:
        """Process jobs until cancelled, or once when ``once`` is true.

        Args:
            queue: Name of the queue.
            concurrency: Maximum number of concurrent executions.
            once: Whether to process a single item before returning.
        """
        workers = max(concurrency or self._concurrency, 1)
        tasks = [
            asyncio.create_task(self._consume(queue, once))
            for _ in range(workers)
        ]
        try:
            await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _consume(self, queue: str | None, once: bool) -> None:
        """Reserve and process jobs for one worker slot."""
        while True:
            snapshot = await self._queue.reserve(
                queue=queue,
                worker=self._worker_id,
            )
            if snapshot is None:
                if once:
                    return
                await asyncio.sleep(self._poll_interval)
                continue
            await self._process(snapshot)
            if once:
                return

    async def _process(self, snapshot: JobSnapshot) -> None:
        """Execute one reserved job, retrying or discarding on failure."""
        try:
            job_type = resolve_job(snapshot.name)
            job = job_type.from_payload(snapshot.payload)
            async with self._container() as request:
                dependencies = await JobResolver(request).dependencies(job)
                if snapshot.timeout is not None:
                    async with asyncio.timeout(snapshot.timeout):
                        await job.handle(**dependencies)
                else:
                    await job.handle(**dependencies)
        except Exception as exc:
            await self._fail(snapshot, exc)
        else:
            await self._queue.complete(snapshot.id)
            logger.info(
                "job_processed",
                job=snapshot.name,
                job_id=str(snapshot.id),
                attempts=snapshot.attempts,
            )
        finally:
            await self._maybe_collect_garbage()

    async def _maybe_collect_garbage(self) -> None:
        """Periodically collect cyclic garbage in this long-running worker."""
        self._jobs_processed += 1
        if self._jobs_processed % self._gc_every_jobs == 0:
            collected = await collect_garbage_async()
            logger.info(
                "garbage_collected",
                collected=collected,
                jobs=self._jobs_processed,
            )

    async def _fail(self, snapshot: JobSnapshot, exc: Exception) -> None:
        """Release or discard a job after a failure."""
        if snapshot.attempts < snapshot.max_attempts:
            delay = snapshot.retry_delay()
            await self._queue.release(snapshot.id, delay=delay)
            logger.warning(
                "job_released",
                job=snapshot.name,
                job_id=str(snapshot.id),
                attempts=snapshot.attempts,
                delay=delay,
            )
            return

        await self._queue.fail(snapshot, exc)
        logger.error(
            "job_failed",
            job=snapshot.name,
            job_id=str(snapshot.id),
            attempts=snapshot.attempts,
            error=str(exc),
        )
