"""Database-backed queue operations used by workers."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from cobalt.app.models.failed_job import FailedJobRecord
from cobalt.app.models.job import JobRecord
from cobalt.app.queue.job_snapshot import JobSnapshot

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncEngine


class DatabaseQueue:
    """Reserve, release and remove persisted jobs."""

    def __init__(
        self,
        engine: AsyncEngine,
        *,
        retry_after: float = 90.0,
    ) -> None:
        """Create a queue bound to ``engine``."""
        self._sessions = async_sessionmaker(engine, expire_on_commit=False)
        self._retry_after = retry_after
        self._reserve_lock = asyncio.Lock()

    async def reserve(
        self,
        *,
        queue: str | None = None,
        worker: str,
    ) -> JobSnapshot | None:
        """Reserve the next available job for ``worker``."""
        async with self._reserve_lock:
            return await self._reserve(queue=queue, worker=worker)

    async def _reserve(
        self,
        *,
        queue: str | None,
        worker: str,
    ) -> JobSnapshot | None:
        """Reserve a job while holding the in-process reservation lock."""
        now = datetime.now(UTC)
        stale = now - timedelta(seconds=self._retry_after)

        async with self._sessions() as session, session.begin():
            statement = select(JobRecord).where(
                JobRecord.available_at <= now,
                or_(
                    JobRecord.reserved_at.is_(None),
                    JobRecord.reserved_at <= stale,
                ),
            )
            if queue is not None:
                statement = statement.where(JobRecord.queue == queue)
            statement = (
                statement.order_by(
                    JobRecord.available_at,
                    JobRecord.created_at,
                )
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            record = (await session.scalars(statement)).first()
            if record is None:
                return None
            record.reserved_at = now
            record.reserved_by = worker
            record.attempts += 1
            await session.flush()
            return self._snapshot(record)

    async def complete(self, job_id: UUID) -> None:
        """Remove a successfully processed job."""
        await self._delete(job_id)

    async def discard(self, job_id: UUID) -> None:
        """Remove a job that exhausted its attempts."""
        await self.complete(job_id)

    async def fail(self, snapshot: JobSnapshot, error: Exception) -> None:
        """Record ``snapshot`` as failed and remove it from the queue."""
        async with self._sessions() as session, session.begin():
            session.add(
                FailedJobRecord(
                    queue=snapshot.queue,
                    name=snapshot.name,
                    payload=dict(snapshot.payload),
                    exception=type(error).__name__,
                    message=str(error),
                    attempts=snapshot.attempts,
                ),
            )
            await session.execute(
                delete(JobRecord).where(JobRecord.id == snapshot.id),
            )

    async def failed_size(self, queue: str | None = None) -> int:
        """Return the number of failed jobs in ``queue``."""
        async with self._sessions() as session:
            statement = select(func.count()).select_from(FailedJobRecord)
            if queue is not None:
                statement = statement.where(FailedJobRecord.queue == queue)
            return int(await session.scalar(statement) or 0)

    async def release(self, job_id: UUID, *, delay: float) -> None:
        """Return a failed job to the queue after ``delay`` seconds."""
        async with self._sessions() as session, session.begin():
            record = await session.get(JobRecord, job_id)
            if record is None:
                return
            record.reserved_at = None
            record.reserved_by = None
            record.available_at = datetime.now(UTC) + timedelta(
                seconds=delay,
            )

    async def size(self, queue: str | None = None) -> int:
        """Return the number of jobs in ``queue``."""
        async with self._sessions() as session:
            statement = select(func.count()).select_from(JobRecord)
            if queue is not None:
                statement = statement.where(JobRecord.queue == queue)
            return int(await session.scalar(statement) or 0)

    async def clear(self, queue: str | None = None) -> int:
        """Delete every job in ``queue`` and return the count."""
        async with self._sessions() as session, session.begin():
            count_statement = select(func.count()).select_from(JobRecord)
            delete_statement = delete(JobRecord)
            if queue is not None:
                count_statement = count_statement.where(
                    JobRecord.queue == queue,
                )
                delete_statement = delete_statement.where(
                    JobRecord.queue == queue,
                )
            removed = int(await session.scalar(count_statement) or 0)
            await session.execute(delete_statement)
            return removed

    async def _delete(self, job_id: UUID) -> None:
        """Delete one job by identifier."""
        async with self._sessions() as session, session.begin():
            await session.execute(
                delete(JobRecord).where(JobRecord.id == job_id),
            )

    @staticmethod
    def _snapshot(record: JobRecord) -> JobSnapshot:
        """Build an immutable snapshot from ``record``."""
        return JobSnapshot(
            id=record.id,
            queue=record.queue,
            name=record.name,
            payload=dict(record.payload),
            attempts=record.attempts,
            max_attempts=record.max_attempts,
            timeout=record.timeout,
            backoff=tuple(record.backoff),
        )
