"""Persist queued jobs through the request session."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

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
