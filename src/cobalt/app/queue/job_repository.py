"""Persist queued jobs through the request session."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select

from cobalt.app.jobs.job import Job
from cobalt.app.models.job import JobRecord
from cobalt.app.repositories.repository import Repository


class JobRepository(Repository[JobRecord]):
    """Queue jobs as part of the current database transaction."""

    model = JobRecord

    async def push(self, job: Job, *, delay: float = 0.0) -> UUID:
        """Stage ``job`` for insertion and return its identifier."""
        record = JobRecord(
            queue=job.queue,
            name=type(job).path(),
            payload=job.payload(),
            max_attempts=max(job.tries, 1),
            timeout=job.timeout,
            backoff=list(job.backoff),
            available_at=datetime.now(UTC) + timedelta(seconds=delay),
        )
        record = await self.save(record)
        return record.id

    async def size(self, queue: str | None = None) -> int:
        """Return the number of jobs waiting in ``queue``."""
        statement = select(func.count()).select_from(JobRecord)
        if queue is not None:
            statement = statement.where(JobRecord.queue == queue)
        return int(await self.session.scalar(statement) or 0)

    async def clear(self, queue: str | None = None) -> int:
        """Delete every job in ``queue`` and return the count."""
        statement = select(func.count()).select_from(JobRecord)
        if queue is not None:
            statement = statement.where(JobRecord.queue == queue)
        removed = int(await self.session.scalar(statement) or 0)
        delete_statement = delete(JobRecord)
        if queue is not None:
            delete_statement = delete_statement.where(
                JobRecord.queue == queue,
            )
        await self.session.execute(delete_statement)
        await self.session.flush()
        return removed
