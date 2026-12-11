"""Integration tests for the user resource."""

import httpx

from tests.integration.helpers import auth_header, register_user


async def test_index_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject unauthenticated listing requests."""
    response = await client.get("/v1/users")

    assert response.status_code == 401


async def test_index_lists_users(client: httpx.AsyncClient) -> None:
    """List registered users."""
    body = await register_user(client)
    headers = auth_header(body["token"])

    response = await client.get("/v1/users", headers=headers)

    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data) == 1
    assert data[0]["id"] == body["user"]["id"]


async def test_show_returns_user(client: httpx.AsyncClient) -> None:
    """Show a single user."""
    body = await register_user(client)
    headers = auth_header(body["token"])
    user_id = body["user"]["id"]

    response = await client.get(f"/v1/users/{user_id}", headers=headers)

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"


async def test_show_missing_user(client: httpx.AsyncClient) -> None:
    """Return 404 for an unknown user."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])

    response = await client.get("/v1/users/999", headers=headers)

    assert response.status_code == 404
    assert response.json()["code"] == "user_not_found"


async def test_update_changes_user(client: httpx.AsyncClient) -> None:
    """Update an existing user."""
    body = await register_user(client)
    headers = auth_header(body["token"])
    user_id = body["user"]["id"]

    response = await client.put(
        f"/v1/users/{user_id}",
        headers=headers,
        json={"name": "Ada Lovelace"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Ada Lovelace"


async def test_update_rejects_duplicate_email(
    client: httpx.AsyncClient,
) -> None:
    """Refuse an update onto another user's email."""
    first = await register_user(client)
    headers = auth_header(first["token"])
    second = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )

    response = await client.put(
        f"/v1/users/{first['user']['id']}",
        headers=headers,
        json={"email": second["user"]["email"]},
    )

    assert response.status_code == 422


async def test_update_missing_user(client: httpx.AsyncClient) -> None:
    """Return 404 when updating an unknown user."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])

    response = await client.put(
        "/v1/users/999",
        headers=headers,
        json={"name": "Nobody"},
    )

    assert response.status_code == 404


async def test_delete_removes_user(client: httpx.AsyncClient) -> None:
    """Delete the current user; its token stops working afterwards."""
    body = await register_user(client)
    headers = auth_header(body["token"])
    user_id = body["user"]["id"]

    deleted = await client.delete(
        f"/v1/users/{user_id}",
        headers=headers,
    )
    missing = await client.get(
        f"/v1/users/{user_id}",
        headers=headers,
    )

    assert deleted.status_code == 204
    assert missing.status_code == 401


async def test_delete_missing_user(client: httpx.AsyncClient) -> None:
    """Return 404 when deleting an unknown user."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])

    response = await client.delete("/v1/users/999", headers=headers)

    assert response.status_code == 404
