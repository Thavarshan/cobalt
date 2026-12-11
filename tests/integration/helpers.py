"""Shared helpers for integration tests."""

from typing import Any

import httpx


def auth_header(token: str) -> dict[str, str]:
    """Build a bearer authorization header."""
    return {"Authorization": f"Bearer {token}"}


async def register_user(
    client: httpx.AsyncClient,
    **overrides: str,
) -> dict[str, Any]:
    """Register a user and return the response body."""
    payload = {
        "name": "Ada",
        "email": "ada@example.com",
        "password": "password123",
        **overrides,
    }
    response = await client.post("/v1/register", json=payload)
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body
