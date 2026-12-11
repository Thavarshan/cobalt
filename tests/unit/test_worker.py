"""Tests for the queue worker."""

from __future__ import annotations

import asyncio
import contextlib
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, cast

from sqlalchemy.ext.asyncio import AsyncSession
from structlog.testing import capture_logs

from cobalt.app.jobs import Job
from cobalt.app.models.job import JobRecord
from cobalt.app.queue.database_queue import DatabaseQueue
from cobalt.app.queue.job_repository import JobRepository
from cobalt.app.queue.worker import QueueWorker

if TYPE_CHECKING:
    import pytest
    from dishka import AsyncContainer
    from sqlalchemy.ext.asyncio import AsyncEngine


class Recorder:
    """Record the jobs that were handled."""

    def __init__(self) -> None:
        """Start with no recorded values."""
        self.values: list[str] = []


class BarrierRecorder:
    """Coordinate two jobs so they must run at the same time."""

    def __init__(self) -> None:
        """Create a barrier for two workers."""
        self.barrier = asyncio.Barrier(2)
        self.values: list[str] = []


class RecordingJob(Job):
    """A job that records its value."""

    value: str

    async def handle(self, recorder: Recorder) -> None:  # type: ignore[override]
        """Record the value."""
        recorder.values.append(self.value)


class ConcurrentJob(Job):
    """A job that waits for another job to start."""

    value: str

    async def handle(self, recorder: BarrierRecorder) -> None:  # type: ignore[override]
        """Synchronise with the other worker."""
        recorder.values.append(self.value)
        await recorder.barrier.wait()


class FailingJob(Job):
    """A job that always fails."""

    tries = 2
    backoff = (0.0,)

    value: str

    async def handle(self, recorder: Recorder) -> None:  # type: ignore[override]
        """Raise after the attempt is recorded."""
        raise RuntimeError("boom")


class SlowJob(Job):
    """A job that exceeds its timeout."""

    timeout = 0.01

    value: str

    async def handle(self, recorder: Recorder) -> None:  # type: ignore[override]
        """Sleep for longer than the timeout."""
        await asyncio.sleep(1)


class FakeRequest:
    """Request-scoped container used by the worker."""

    def __init__(self, services: dict[type[Any], Any]) -> None:
        """Store the available services."""
        self._services = services

    async def __aenter__(self) -> FakeRequest:
        """Enter the request scope."""
        return self

    async def __aexit__(
        self,
        _exc_type: object,
        exc: object,
        _traceback: object,
    ) -> None:
        """Leave the request scope."""
        return

    async def get(self, dependency: type[Any]) -> Any:
        """Return the service registered for ``dependency``."""
        return self._services[dependency]


class FakeContainer:
    """Container that opens fake request scopes."""

    def __init__(self, services: dict[type[Any], Any]) -> None:
        """Store the available services."""
        self._services = services

    def __call__(self) -> FakeRequest:
        """Open a new request scope."""
        return FakeRequest(self._services)


async def enqueue(engine: AsyncEngine, job: Job) -> Any:
    """Persist and commit ``job``."""
    async with AsyncSession(engine) as session:
        job_id = await JobRepository(session).push(job)
        await session.commit()
        return job_id


def build_worker(
    queue: DatabaseQueue,
    services: dict[type[Any], Any],
    *,
    concurrency: int = 2,
) -> QueueWorker:
    """Build a worker with a fake container."""
    container = cast("AsyncContainer", FakeContainer(services))
    return QueueWorker(queue, container, concurrency=concurrency)


async def test_worker_processes_a_job(engine: AsyncEngine) -> None:
    """Reserve, execute and remove a successful job."""
    queue = DatabaseQueue(engine)
    recorder = Recorder()
    await enqueue(engine, RecordingJob(value="hello"))
    worker = build_worker(queue, {Recorder: recorder})

    with capture_logs() as logs:
        await worker.work(once=True)

    assert recorder.values == ["hello"]
    assert await queue.size() == 0
    assert logs[0]["event"] == "job_processed"
    assert logs[0]["job"] == RecordingJob.path()


async def test_worker_stops_when_the_queue_is_empty(
    engine: AsyncEngine,
) -> None:
    """Return immediately when there is nothing to process."""
    worker = build_worker(DatabaseQueue(engine), {})

    await worker.work(once=True)


async def test_worker_processes_jobs_concurrently(
    engine: AsyncEngine,
) -> None:
    """Run multiple jobs in parallel when concurrency allows it."""
    queue = DatabaseQueue(engine)
    recorder = BarrierRecorder()
    await enqueue(engine, ConcurrentJob(value="one"))
    await enqueue(engine, ConcurrentJob(value="two"))
    worker = build_worker(
        queue,
        {BarrierRecorder: recorder},
        concurrency=2,
    )

    await asyncio.wait_for(worker.work(once=True, concurrency=2), timeout=2)

    assert sorted(recorder.values) == ["one", "two"]


async def test_worker_retries_then_discards(engine: AsyncEngine) -> None:
    """Release a failed job until it exhausts its attempts."""
    queue = DatabaseQueue(engine)
    job_id = await enqueue(engine, FailingJob(value="hello"))
    worker = build_worker(queue, {Recorder: Recorder()})

    with capture_logs() as first:
        await worker.work(once=True)

    assert first[0]["event"] == "job_released"
    assert await queue.size() == 1
    async with AsyncSession(engine) as session:
        record = await session.get(JobRecord, job_id)
        assert record is not None
        assert record.attempts == 1
        assert record.reserved_at is None

    with capture_logs() as second:
        await worker.work(once=True)

    assert second[0]["event"] == "job_failed"
    assert await queue.size() == 0


async def test_worker_discards_jobs_that_time_out(
    engine: AsyncEngine,
) -> None:
    """Discard a job that exceeds its timeout."""
    queue = DatabaseQueue(engine)
    await enqueue(engine, SlowJob(value="slow"))
    worker = build_worker(queue, {Recorder: Recorder()})

    with capture_logs() as logs:
        await worker.work(once=True)

    assert logs[0]["event"] == "job_failed"
    assert await queue.size() == 0


async def test_worker_discards_unknown_jobs(engine: AsyncEngine) -> None:
    """Discard jobs whose class cannot be resolved."""
    queue = DatabaseQueue(engine)
    async with AsyncSession(engine) as session:
        session.add(
            JobRecord(
                queue="default",
                name="tests.unit.test_worker:Missing",
                payload={},
                attempts=0,
                max_attempts=1,
                available_at=datetime.now(UTC),
                backoff=[],
            ),
        )
        await session.commit()
    worker = build_worker(queue, {})

    with capture_logs() as logs:
        await worker.work(once=True)

    assert logs[0]["event"] == "job_failed"
    assert await queue.size() == 0


async def test_worker_polls_an_empty_queue_until_cancelled(
    engine: AsyncEngine,
) -> None:
    """Keep polling while no jobs are available."""
    container = cast("AsyncContainer", FakeContainer({}))
    worker = QueueWorker(
        DatabaseQueue(engine),
        container,
        concurrency=1,
        poll_interval=0.01,
    )

    task = asyncio.create_task(worker.work())
    await asyncio.sleep(0.05)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task


async def test_worker_keeps_running_after_processing(
    engine: AsyncEngine,
) -> None:
    """Continually poll after processing a job."""
    recorder = Recorder()
    await enqueue(engine, RecordingJob(value="hello"))
    worker = QueueWorker(
        DatabaseQueue(engine),
        cast("AsyncContainer", FakeContainer({Recorder: recorder})),
        concurrency=1,
        poll_interval=0.01,
    )

    task = asyncio.create_task(worker.work())
    for _ in range(100):
        if recorder.values:
            break
        await asyncio.sleep(0.01)
    # Let the worker finish the job and loop back to polling.
    await asyncio.sleep(0.05)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task

    assert recorder.values == ["hello"]


async def test_worker_collects_garbage_periodically(
    engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Collect garbage after the configured number of jobs."""
    calls: list[int] = []

    async def fake_collect() -> int:
        calls.append(1)
        return 7

    monkeypatch.setattr(
        "cobalt.app.queue.worker.collect_garbage_async",
        fake_collect,
    )
    recorder = Recorder()
    await enqueue(engine, RecordingJob(value="hello"))
    worker = QueueWorker(
        DatabaseQueue(engine),
        cast("AsyncContainer", FakeContainer({Recorder: recorder})),
        concurrency=1,
        gc_every_jobs=1,
    )

    await worker.work(once=True)

    assert recorder.values == ["hello"]
    assert calls == [1]
