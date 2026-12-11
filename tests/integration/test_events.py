"""Integration tests for domain event wiring."""

from typing import Any

import httpx
from structlog.testing import capture_logs


async def register(client: httpx.AsyncClient) -> dict[str, Any]:
    """Register a user and return the response body."""
    response = await client.post(
        "/api/v1/register",
        json={
            "name": "Ada",
            "email": "ada@example.com",
            "password": "password123",
        },
    )
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


async def test_registration_triggers_event_listeners(
    client: httpx.AsyncClient,
) -> None:
    """Send mail, notifications and broadcasts when a user registers."""
    with capture_logs() as logs:
        await register(client)

    event_names = {entry["event"] for entry in logs}

    assert "mail_sent" in event_names
    assert "notification_sent" in event_names
    assert "event_broadcast" in event_names
    assert "user_event" in event_names


async def test_logout_triggers_logout_event(
    client: httpx.AsyncClient,
) -> None:
    """Emit a logout event when an authenticated user logs out."""
    body = await register(client)
    headers = {"Authorization": f"Bearer {body['token']}"}

    with capture_logs() as logs:
        response = await client.post("/api/v1/logout", headers=headers)

    assert response.status_code == 204
    assert any(entry.get("event_name") == "UserLoggedOut" for entry in logs)
