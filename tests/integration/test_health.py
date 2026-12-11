"""Integration tests for health and API documentation."""

import httpx


async def test_health_check(client: httpx.AsyncClient) -> None:
    """Serve the health endpoint."""
    response = await client.get("/up")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_openapi_document_lists_routes(
    client: httpx.AsyncClient,
) -> None:
    """Expose the API routes in the OpenAPI document."""
    response = await client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/api/v1/register" in paths
    assert "/api/v1/users/{user_id}" in paths
