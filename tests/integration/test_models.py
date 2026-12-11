"""Integration tests for the model catalog."""

import httpx

from tests.integration.helpers import auth_header, register_user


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
    body = await register_user(client)
    headers = auth_header(body["token"])

    response = await client.get("/v1/models", headers=headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["default"] == "gpt-4o-mini"
    assert [model["id"] for model in payload["data"]] == [
        "gpt-4o-mini",
        "gpt-4o",
    ]
