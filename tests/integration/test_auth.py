"""Integration tests for JWT authentication."""

from typing import Any

import httpx

from cobalt.app.auth.jwt import JwtService
from cobalt.config import Config, load_config

REGISTER: dict[str, str] = {
    "name": "Ada",
    "email": "ada@example.com",
    "password": "password123",
}


def auth_header(token: str) -> dict[str, str]:
    """Build a bearer authorization header."""
    return {"Authorization": f"Bearer {token}"}


async def register(
    client: httpx.AsyncClient,
    **overrides: str,
) -> dict[str, Any]:
    """Register a user and return the response body."""
    response = await client.post(
        "/v1/register",
        json={**REGISTER, **overrides},
    )
    assert response.status_code == 201
    result: dict[str, Any] = response.json()
    return result


async def test_register_returns_token_and_user(
    client: httpx.AsyncClient,
) -> None:
    """Register a user and return an access token."""
    body = await register(client)

    assert body["token_type"] == "Bearer"
    assert body["expires_in"] == 3600
    assert body["user"]["email"] == "ada@example.com"
    assert "password" not in body["user"]


async def test_register_rejects_duplicate_email(
    client: httpx.AsyncClient,
) -> None:
    """Refuse to register an existing email."""
    await register(client)

    response = await client.post("/v1/register", json=REGISTER)

    assert response.status_code == 422
    assert response.json()["message"] == (
        "The email ada@example.com is already registered."
    )
    assert response.json()["code"] == "email_already_registered"


async def test_register_validates_payload(
    client: httpx.AsyncClient,
) -> None:
    """Return structured validation errors."""
    response = await client.post(
        "/v1/register",
        json={"name": "", "email": "bad", "password": "short"},
    )

    assert response.status_code == 422
    payload = response.json()
    assert payload["message"] == "The request payload is invalid."
    assert payload["code"] == "validation_error"
    assert set(payload["errors"]) == {"name", "email", "password"}


async def test_login_returns_token(client: httpx.AsyncClient) -> None:
    """Authenticate valid credentials."""
    await register(client)

    response = await client.post(
        "/v1/login",
        json={
            "email": "ada@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 200
    assert response.json()["token"]


async def test_login_rejects_bad_credentials(
    client: httpx.AsyncClient,
) -> None:
    """Reject a login with the wrong password."""
    await register(client)

    response = await client.post(
        "/v1/login",
        json={
            "email": "ada@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 422
    assert response.json()["message"] == (
        "These credentials do not match our records."
    )
    assert response.json()["code"] == "invalid_credentials"


async def test_me_returns_current_user(client: httpx.AsyncClient) -> None:
    """Return the user referenced by the token."""
    body = await register(client)

    response = await client.get(
        "/v1/me",
        headers=auth_header(body["token"]),
    )

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"


async def test_me_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject a request without a bearer token."""
    response = await client.get("/v1/me")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_me_rejects_invalid_token(client: httpx.AsyncClient) -> None:
    """Reject a token that cannot be verified."""
    response = await client.get(
        "/v1/me",
        headers=auth_header("not-a-token"),
    )

    assert response.status_code == 401


async def test_me_rejects_expired_token(client: httpx.AsyncClient) -> None:
    """Reject a token whose lifetime has elapsed."""
    config = load_config()
    guard = config.section("auth.guards.api")
    expired = Config(
        {
            "app": config.section("app"),
            "auth": {
                "default": "api",
                "guards": {"api": {**guard, "ttl": -1}},
            },
        },
    )
    token, _ = JwtService(expired).encode(1)

    response = await client.get(
        "/v1/me",
        headers=auth_header(token),
    )

    assert response.status_code == 401


async def test_logout(client: httpx.AsyncClient) -> None:
    """End an authenticated request."""
    body = await register(client)

    response = await client.post(
        "/v1/logout",
        headers=auth_header(body["token"]),
    )

    assert response.status_code == 204


async def test_logout_revokes_the_token(
    client: httpx.AsyncClient,
) -> None:
    """Reject the token used to log out on later requests."""
    body = await register(client)
    headers = auth_header(body["token"])

    await client.post("/v1/logout", headers=headers)
    response = await client.get("/v1/me", headers=headers)

    assert response.status_code == 401


async def test_password_change_revokes_the_token(
    client: httpx.AsyncClient,
) -> None:
    """Reject tokens issued before a password change."""
    body = await register(client)
    headers = auth_header(body["token"])
    user_id = body["user"]["id"]

    updated = await client.put(
        f"/v1/users/{user_id}",
        headers=headers,
        json={"password": "new-password-123"},
    )
    assert updated.status_code == 200

    rejected = await client.get("/v1/me", headers=headers)
    assert rejected.status_code == 401

    logged_in = await client.post(
        "/v1/login",
        json={"email": "ada@example.com", "password": "new-password-123"},
    )
    assert logged_in.status_code == 200


async def test_user_list_contains_only_the_current_user(
    client: httpx.AsyncClient,
) -> None:
    """Never expose other users through the collection endpoint."""
    first = await register(client)
    await register(client, email="grace@example.com")

    response = await client.get(
        "/v1/users",
        headers=auth_header(first["token"]),
    )

    assert response.status_code == 200
    assert [user["email"] for user in response.json()["data"]] == [
        "ada@example.com",
    ]


async def test_user_cannot_access_another_user(
    client: httpx.AsyncClient,
) -> None:
    """Forbid showing, updating and deleting another user's record."""
    first = await register(client)
    second = await register(client, email="grace@example.com")
    headers = auth_header(first["token"])
    other_id = second["user"]["id"]

    shown = await client.get(f"/v1/users/{other_id}", headers=headers)
    updated = await client.put(
        f"/v1/users/{other_id}",
        headers=headers,
        json={"name": "Grace Hopper"},
    )
    deleted = await client.delete(
        f"/v1/users/{other_id}",
        headers=headers,
    )

    assert shown.status_code == 403
    assert shown.json()["code"] == "forbidden"
    assert updated.status_code == 403
    assert deleted.status_code == 403
