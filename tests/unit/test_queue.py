"""Tests for queue persistence, dispatching and dependency resolution."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, cast
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from structlog.testing import capture_logs

from cobalt.app.contracts.mailer import Mailer
from cobalt.app.jobs import Job
from cobalt.app.models.failed_job import FailedJobRecord
from cobalt.app.models.job import JobRecord
from cobalt.app.queue.database_queue import DatabaseQueue
from cobalt.app.queue.dispatcher import QueueDispatcher
from cobalt.app.queue.job_repository import JobRepository
from cobalt.app.queue.job_resolver import JobResolver
from cobalt.app.queue.job_snapshot import JobSnapshot
from cobalt.app.queue.worker import QueueWorker
from tests.unit.fakes import RecordingMailer

if TYPE_CHECKING:
    from dishka import AsyncContainer


class QueueJob(Job):
    """A job stored on a named queue."""

    queue = "reports"
    tries = 2
    backoff = (1.0, 5.0)
    timeout = 10.0

    value: str

    async def handle(self) -> None:
        """Do nothing."""


class ResolvedJob(Job):
    """A job whose handler declares a service dependency."""

    value: str

    async def handle(self, mailer: Mailer) -> None:  # type: ignore[override]
        """Use the injected mailer."""


class DefaultDependencyJob(Job):
    """A job whose handler has a defaulted service argument."""

    value: str

    async def handle(self, mailer: Mailer | None = None) -> None:
        """Ignore the optional mailer."""


class UnannotatedJob(Job):
    """A job with an unannotated handler argument."""

    value: str

    async def handle(  # type: ignore[override, no-untyped-def]
        self,
        mailer,
    ) -> None:
        """Ignore the argument."""


class FakeContainer:
    """Resolve dependencies from a fixed mapping."""

    def __init__(self, services: dict[type[Any], Any]) -> None:
        """Store the available services."""
        self._services = services

    async def get(self, dependency: type[Any]) -> Any:
        """Return the service registered for ``dependency``."""
        return self._services[dependency]


async def enqueue(engine: AsyncEngine, job: Job) -> Any:
    """Persist and commit ``job`` for worker tests."""
    async with AsyncSession(engine) as session:
        job_id = await JobRepository(session).push(job)
        await session.commit()
        return job_id


async def test_job_repository_persists_job_metadata(
    session: AsyncSession,
) -> None:
    """Store queue metadata alongside the serialised payload."""
    repository = JobRepository(session)

    job_id = await repository.push(QueueJob(value="hello"))

    record = await session.get(JobRecord, job_id)
    assert record is not None
    assert record.queue == "reports"
    assert record.name == QueueJob.path()
    assert record.payload == {"value": "hello"}
    assert record.max_attempts == 2
    assert record.timeout == 10.0
    assert record.backoff == [1.0, 5.0]
    assert record.attempts == 0
    assert record.available_at is not None


async def test_job_repository_applies_a_delay(session: AsyncSession) -> None:
    """Delay availability without changing the payload."""
    before = datetime.now(UTC)

    job_id = await JobRepository(session).push(
        QueueJob(value="later"),
        delay=30,
    )

    record = await session.get(JobRecord, job_id)
    assert record is not None
    assert record.available_at >= (before + timedelta(seconds=30)).replace(
        tzinfo=None
    )


async def test_dispatcher_persists_and_logs(session: AsyncSession) -> None:
    """Persist a dispatched job and log its metadata."""
    dispatcher = QueueDispatcher(JobRepository(session))

    with capture_logs() as logs:
        job_id = await dispatcher.dispatch(QueueJob(value="hello"), delay=5)

    record = await session.get(JobRecord, job_id)
    assert record is not None
    assert logs[0]["event"] == "job_dispatched"
    assert logs[0]["job"] == "QueueJob"
    assert logs[0]["queue"] == "reports"
    assert logs[0]["delay"] == 5


async def test_database_queue_reserves_and_completes(
    engine: AsyncEngine,
) -> None:
    """Reserve a waiting job and remove it when complete."""
    queue = DatabaseQueue(engine)
    job_id = await enqueue(engine, QueueJob(value="hello"))

    snapshot = await queue.reserve(worker="worker-1")

    assert snapshot is not None
    assert snapshot.id == job_id
    assert snapshot.name == QueueJob.path()
    assert snapshot.payload == {"value": "hello"}
    assert snapshot.attempts == 1
    assert snapshot.max_attempts == 2
    assert snapshot.timeout == 10.0
    assert snapshot.backoff == (1.0, 5.0)
    assert await queue.reserve(worker="worker-2") is None

    await queue.complete(job_id)

    assert await queue.size() == 0


async def test_database_queue_filters_by_queue(engine: AsyncEngine) -> None:
    """Only reserve jobs from the requested queue."""
    queue = DatabaseQueue(engine)
    await enqueue(engine, QueueJob(value="report"))

    assert await queue.reserve(queue="mail", worker="worker") is None
    snapshot = await queue.reserve(queue="reports", worker="worker")
    assert snapshot is not None
    assert snapshot.payload == {"value": "report"}


async def test_database_queue_releases_a_job(engine: AsyncEngine) -> None:
    """Release a failed job for another attempt."""
    queue = DatabaseQueue(engine)
    job_id = await enqueue(engine, QueueJob(value="hello"))
    await queue.reserve(worker="worker-1")

    await queue.release(job_id, delay=0)
    snapshot = await queue.reserve(worker="worker-2")

    assert snapshot is not None
    assert snapshot.attempts == 2


async def test_database_queue_release_ignores_missing_jobs(
    engine: AsyncEngine,
) -> None:
    """Ignore release requests for jobs that no longer exist."""
    queue = DatabaseQueue(engine)
    job_id = await enqueue(engine, QueueJob(value="hello"))
    await queue.complete(job_id)

    await queue.release(job_id, delay=0)


async def test_database_queue_reclaims_stale_reservations(
    engine: AsyncEngine,
) -> None:
    """Reclaim jobs whose worker stopped without completing them."""
    queue = DatabaseQueue(engine, retry_after=1)
    job_id = await enqueue(engine, QueueJob(value="hello"))
    assert await queue.reserve(worker="worker-1") is not None

    async with AsyncSession(engine) as session:
        record = await session.get(JobRecord, job_id)
        assert record is not None
        record.reserved_at = datetime.now(UTC) - timedelta(seconds=5)
        await session.commit()

    snapshot = await queue.reserve(worker="worker-2")

    assert snapshot is not None
    assert snapshot.attempts == 2


async def test_database_queue_counts_and_discards(
    engine: AsyncEngine,
) -> None:
    """Count, discard and clear persisted jobs."""
    queue = DatabaseQueue(engine)
    first = await enqueue(engine, QueueJob(value="one"))
    await enqueue(engine, QueueJob(value="two"))

    assert await queue.size() == 2
    assert await queue.size("reports") == 2
    assert await queue.size("mail") == 0
    assert await queue.clear("mail") == 0

    await queue.discard(first)

    assert await queue.size() == 1
    assert await queue.clear() == 1
    assert await queue.size() == 0


async def test_database_queue_discard_ignores_missing_jobs(
    engine: AsyncEngine,
) -> None:
    """Ignore discards for jobs that no longer exist."""
    queue = DatabaseQueue(engine)
    job_id = await enqueue(engine, QueueJob(value="hello"))
    await queue.complete(job_id)

    await queue.discard(job_id)


async def test_database_queue_records_failed_jobs(
    engine: AsyncEngine,
) -> None:
    """Move an exhausted job into the failed jobs record."""
    queue = DatabaseQueue(engine)
    await enqueue(engine, QueueJob(value="hello"))
    snapshot = await queue.reserve(worker="worker-1")
    assert snapshot is not None

    await queue.fail(snapshot, RuntimeError("boom"))

    assert await queue.size() == 0
    assert await queue.failed_size() == 1
    assert await queue.failed_size("reports") == 1
    assert await queue.failed_size("mail") == 0
    async with AsyncSession(engine) as session:
        record = (await session.scalars(select(FailedJobRecord))).one()
        assert record.queue == "reports"
        assert record.name == QueueJob.path()
        assert record.payload == {"value": "hello"}
        assert record.exception == "RuntimeError"
        assert record.message == "boom"
        assert record.attempts == 1


async def test_job_resolver_resolves_services() -> None:
    """Resolve the service types declared by a handler."""
    mailer = RecordingMailer()
    resolver = JobResolver(
        cast("AsyncContainer", FakeContainer({Mailer: mailer})),
    )

    dependencies = await resolver.dependencies(
        ResolvedJob(value="hello"),
    )

    assert dependencies == {"mailer": mailer}


async def test_job_resolver_skips_default_arguments() -> None:
    """Leave defaulted handler arguments to the job."""
    resolver = JobResolver(
        cast("AsyncContainer", FakeContainer({})),
    )

    assert (
        await resolver.dependencies(
            DefaultDependencyJob(value="hello"),
        )
        == {}
    )


async def test_job_resolver_requires_annotations() -> None:
    """Reject handlers with unannotated dependencies."""
    resolver = JobResolver(
        cast("AsyncContainer", FakeContainer({})),
    )

    with pytest.raises(Exception, match="could not be resolved"):
        await resolver.dependencies(UnannotatedJob(value="hello"))


def test_backoff_uses_the_last_configured_delay() -> None:
    """Clamp the backoff index for later attempts."""
    snapshot = JobSnapshot(
        id=uuid4(),
        name=QueueJob.path(),
        queue="reports",
        payload={},
        attempts=9,
        max_attempts=10,
        timeout=None,
        backoff=(1.0, 5.0),
    )

    assert QueueWorker._backoff(snapshot) == 5.0


def test_backoff_defaults_to_zero() -> None:
    """Return no delay when a job has no backoff configured."""
    snapshot = JobSnapshot(
        id=uuid4(),
        name=QueueJob.path(),
        queue="reports",
        payload={},
        attempts=1,
        max_attempts=1,
        timeout=None,
        backoff=(),
    )

    assert QueueWorker._backoff(snapshot) == 0.0
