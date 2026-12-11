"""Integration tests for AI workflow runs."""

import httpx
from fastapi import FastAPI

from cobalt.app.queue.database_queue import DatabaseQueue

REGISTER: dict[str, str] = {
    "name": "Ada",
    "email": "ada@example.com",
    "password": "password123",
}


async def test_workflow_run_is_queued(
    client: httpx.AsyncClient,
    application: FastAPI,
) -> None:
    """Queue a workflow run for an authenticated user."""
    registered = await client.post("/v1/register", json=REGISTER)
    assert registered.status_code == 201
    token = registered.json()["token"]

    response = await client.post(
        "/v1/workflows/runs",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "Summarize Cobalt"},
    )

    assert response.status_code == 202
    assert response.json()["job_id"]
    queue = await application.state.container.get(DatabaseQueue)
    assert await queue.size("ai") == 1


async def test_workflow_run_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject workflow runs without a bearer token."""
    response = await client.post(
        "/v1/workflows/runs",
        json={"prompt": "Summarize Cobalt"},
    )

    assert response.status_code == 401
