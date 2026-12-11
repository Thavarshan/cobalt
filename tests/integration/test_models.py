"""Integration tests for the model catalog."""

import httpx


async def register(client: httpx.AsyncClient) -> dict[str, str]:
    """Register a user and return bearer headers."""
    response = await client.post(
        "/v1/register",
        json={
            "name": "Ada",
            "email": "ada@example.com",
            "password": "password123",
        },
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['token']}"}


async def test_models_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Protect the catalog behind bearer authentication."""
    response = await client.get("/v1/models")

    assert response.status_code == 401


async def test_models_lists_the_catalog(
    client: httpx.AsyncClient,
) -> None:
    """Return the configured models and the default model."""
    headers = await register(client)

    response = await client.get("/v1/models", headers=headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["default"] == "gpt-4o-mini"
    assert [model["id"] for model in payload["data"]] == [
        "gpt-4o-mini",
        "gpt-4o",
    ]
