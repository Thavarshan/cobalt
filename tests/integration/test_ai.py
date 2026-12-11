"""Integration tests for AI workflow runs."""

from uuid import uuid4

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
    """Queue a workflow run and read it back while queued."""
    registered = await client.post("/v1/register", json=REGISTER)
    assert registered.status_code == 201
    token = registered.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post(
        "/v1/workflows/runs",
        headers=headers,
        json={"prompt": "Summarize Cobalt"},
    )

    assert response.status_code == 202
    run_id = response.json()["run_id"]
    queue = await application.state.container.get(DatabaseQueue)
    assert await queue.size("ai") == 1

    shown = await client.get(f"/v1/workflows/runs/{run_id}", headers=headers)

    assert shown.status_code == 200
    assert shown.json()["status"] == "queued"
    assert shown.json()["prompt"] == "Summarize Cobalt"


async def test_workflow_run_requires_ownership(
    client: httpx.AsyncClient,
) -> None:
    """Forbid reading another user's run and 404 unknown runs."""
    registered = await client.post("/v1/register", json=REGISTER)
    token = registered.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    created = await client.post(
        "/v1/workflows/runs",
        headers=headers,
        json={"prompt": "Summarize Cobalt"},
    )
    run_id = created.json()["run_id"]

    other = await client.post(
        "/v1/register",
        json={**REGISTER, "name": "Grace", "email": "grace@example.com"},
    )
    other_headers = {"Authorization": f"Bearer {other.json()['token']}"}

    forbidden = await client.get(
        f"/v1/workflows/runs/{run_id}",
        headers=other_headers,
    )
    missing = await client.get(
        f"/v1/workflows/runs/{uuid4()}",
        headers=headers,
    )

    assert forbidden.status_code == 403
    assert missing.status_code == 404


async def test_workflow_run_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject workflow runs without a bearer token."""
    response = await client.post(
        "/v1/workflows/runs",
        json={"prompt": "Summarize Cobalt"},
    )

    assert response.status_code == 401
