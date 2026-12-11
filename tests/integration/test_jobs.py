"""Integration tests for queued jobs."""

import httpx
from fastapi import FastAPI
from structlog.testing import capture_logs

from cobalt.app.queue.database_queue import DatabaseQueue
from cobalt.app.queue.worker import QueueWorker


async def register(client: httpx.AsyncClient) -> None:
    """Register a user, which queues a welcome email."""
    response = await client.post(
        "/v1/register",
        json={
            "name": "Ada",
            "email": "ada@example.com",
            "password": "password123",
        },
    )
    assert response.status_code == 201


async def test_worker_processes_a_queued_welcome_email(
    client: httpx.AsyncClient,
    application: FastAPI,
) -> None:
    """Run a queued mail job through the full worker stack."""
    container = application.state.container
    queue = await container.get(DatabaseQueue)
    await register(client)

    assert await queue.size("mail") == 1

    worker = await container.get(QueueWorker)
    with capture_logs() as logs:
        await worker.work(once=True)

    assert await queue.size("mail") == 0
    assert any(entry["event"] == "mail_not_configured" for entry in logs)
