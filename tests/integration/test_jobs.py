"""Integration tests for queued jobs."""

import httpx
from fastapi import FastAPI
from structlog.testing import capture_logs

from cobalt.app.queue.database_queue import DatabaseQueue
from cobalt.app.queue.worker import QueueWorker
from tests.integration.helpers import register_user


async def test_worker_processes_a_queued_welcome_email(
    client: httpx.AsyncClient,
    application: FastAPI,
) -> None:
    """Release a welcome email job whose mailer is not configured."""
    container = application.state.container
    queue = await container.get(DatabaseQueue)
    await register_user(client)

    assert await queue.size("mail") == 1

    worker = await container.get(QueueWorker)
    with capture_logs() as logs:
        await worker.work(once=True)

    assert await queue.size("mail") == 1
    assert await queue.failed_size("mail") == 0
    assert any(entry["event"] == "job_released" for entry in logs)
