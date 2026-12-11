"""Integration tests for the default middleware stack."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import httpx


async def test_cors_headers_are_added(client: httpx.AsyncClient) -> None:
    """Expose CORS headers on normal responses."""
    response = await client.get(
        "/up",
        headers={"Origin": "https://example.com"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"


async def test_profiling_header_is_added(client: httpx.AsyncClient) -> None:
    """Expose request duration through Server-Timing."""
    response = await client.get("/up")

    assert response.headers["server-timing"].startswith("app;dur=")


async def test_browser_requests_are_rejected(client: httpx.AsyncClient) -> None:
    """Reject requests that ask for an HTML page."""
    response = await client.get(
        "/up",
        headers={"Accept": "text/html"},
    )

    assert response.status_code == 406


async def test_unknown_routes_are_not_authentication_errors(
    client: httpx.AsyncClient,
) -> None:
    """Let the router return 404 for paths outside the API."""
    response = await client.get("/missing")

    assert response.status_code == 404


async def test_protected_api_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Protect paths under the configured auth prefix."""
    response = await client.get("/api/v1/users")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
