"""Integration tests for the user resource."""

from typing import Any

import httpx


def auth_header(token: str) -> dict[str, str]:
    """Build a bearer authorization header."""
    return {"Authorization": f"Bearer {token}"}


async def register_user(
    client: httpx.AsyncClient,
    *,
    name: str = "Ada",
    email: str = "ada@example.com",
) -> tuple[dict[str, Any], dict[str, str]]:
    """Register a user and return the body and auth headers."""
    response = await client.post(
        "/api/v1/register",
        json={"name": name, "email": email, "password": "password123"},
    )
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body, auth_header(body["token"])


async def test_index_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject unauthenticated listing requests."""
    response = await client.get("/api/v1/users")

    assert response.status_code == 401


async def test_index_lists_users(client: httpx.AsyncClient) -> None:
    """List registered users."""
    body, headers = await register_user(client)

    response = await client.get("/api/v1/users", headers=headers)

    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data) == 1
    assert data[0]["id"] == body["user"]["id"]


async def test_show_returns_user(client: httpx.AsyncClient) -> None:
    """Show a single user."""
    body, headers = await register_user(client)
    user_id = body["user"]["id"]

    response = await client.get(f"/api/v1/users/{user_id}", headers=headers)

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"


async def test_show_missing_user(client: httpx.AsyncClient) -> None:
    """Return 404 for an unknown user."""
    _, headers = await register_user(client)

    response = await client.get("/api/v1/users/999", headers=headers)

    assert response.status_code == 404


async def test_store_creates_user(client: httpx.AsyncClient) -> None:
    """Create a user through the API."""
    _, headers = await register_user(client)

    response = await client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "name": "Grace",
            "email": "grace@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "grace@example.com"


async def test_store_rejects_duplicate_email(
    client: httpx.AsyncClient,
) -> None:
    """Refuse to create a user with an existing email."""
    body, headers = await register_user(client)

    response = await client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "name": "Grace",
            "email": body["user"]["email"],
            "password": "password123",
        },
    )

    assert response.status_code == 422


async def test_store_validates_payload(client: httpx.AsyncClient) -> None:
    """Return validation errors for an invalid payload."""
    _, headers = await register_user(client)

    response = await client.post(
        "/api/v1/users",
        headers=headers,
        json={"name": "", "email": "bad", "password": "short"},
    )

    assert response.status_code == 422
    assert response.json()["message"] == "The given data was invalid."


async def test_update_changes_user(client: httpx.AsyncClient) -> None:
    """Update an existing user."""
    body, headers = await register_user(client)
    user_id = body["user"]["id"]

    response = await client.put(
        f"/api/v1/users/{user_id}",
        headers=headers,
        json={"name": "Ada Lovelace"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Ada Lovelace"


async def test_update_rejects_duplicate_email(
    client: httpx.AsyncClient,
) -> None:
    """Refuse an update onto another user's email."""
    first, headers = await register_user(client)
    second, _ = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )

    response = await client.put(
        f"/api/v1/users/{first['user']['id']}",
        headers=headers,
        json={"email": second["user"]["email"]},
    )

    assert response.status_code == 422


async def test_update_missing_user(client: httpx.AsyncClient) -> None:
    """Return 404 when updating an unknown user."""
    _, headers = await register_user(client)

    response = await client.put(
        "/api/v1/users/999",
        headers=headers,
        json={"name": "Nobody"},
    )

    assert response.status_code == 404


async def test_delete_removes_user(client: httpx.AsyncClient) -> None:
    """Delete a user and return 404 afterwards."""
    _, headers = await register_user(client)
    other, _ = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_id = other["user"]["id"]

    deleted = await client.delete(
        f"/api/v1/users/{other_id}",
        headers=headers,
    )
    missing = await client.get(
        f"/api/v1/users/{other_id}",
        headers=headers,
    )

    assert deleted.status_code == 204
    assert missing.status_code == 404


async def test_delete_missing_user(client: httpx.AsyncClient) -> None:
    """Return 404 when deleting an unknown user."""
    _, headers = await register_user(client)

    response = await client.delete("/api/v1/users/999", headers=headers)

    assert response.status_code == 404
