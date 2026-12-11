"""Tests for HTTP middleware."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import httpx
import pytest
from fastapi import FastAPI
from starlette.requests import Request
from starlette.responses import JSONResponse

from cobalt.app.contracts.rate_limit import RateLimiter
from cobalt.app.exceptions import TooManyRequestsError
from cobalt.app.http.middleware.cors import CorsMiddleware
from cobalt.app.http.middleware.force_json import (
    ForceJsonMiddleware,
    accepts_json,
    is_json_content_type,
)
from cobalt.app.http.middleware.profiling import ProfilingMiddleware
from cobalt.app.http.middleware.throttle import throttle
from cobalt.app.repositories.rate_limit import SqlRateLimitRepository
from cobalt.app.support.path import matches_path
from cobalt.config import Config

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from cobalt.app.http.middleware import MiddlewareClass


def build_app(
    middleware: MiddlewareClass,
    *,
    config: dict[str, Any] | None = None,
) -> FastAPI:
    """Build a small app wrapped in ``middleware``."""
    app = FastAPI()
    app.state.config = Config(config or {})

    @app.get("/ping")
    async def ping() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/echo")
    async def echo() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/docs")
    async def docs() -> dict[str, str]:
        return {"status": "docs"}

    @app.get("/timed")
    async def timed() -> JSONResponse:
        return JSONResponse(
            {"status": "ok"},
            headers={"Server-Timing": "db;dur=1"},
        )

    app.add_middleware(middleware)
    return app


async def request(
    app: FastAPI,
    method: str,
    path: str,
    **kwargs: Any,
) -> httpx.Response:
    """Send a request to ``app``."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        return await client.request(method, path, **kwargs)


def test_json_content_type() -> None:
    """Recognise JSON and JSON-derived media types."""
    assert is_json_content_type("application/json")
    assert is_json_content_type("application/json; charset=utf-8")
    assert is_json_content_type("application/vnd.api+json")
    assert not is_json_content_type("text/plain")


def test_matches_path_accepts_exact_and_nested_paths() -> None:
    """Match a prefix itself and any path below it."""
    assert matches_path("/v1/users", ["/v1"])
    assert matches_path("/v1", ["/v1"])
    assert matches_path("/v1/", ["/v1"])
    assert not matches_path("/v2/users", ["/v1"])
    assert not matches_path("/v1/users", [])


def test_accepts_json() -> None:
    """Recognise Accept headers that permit JSON responses."""
    assert accepts_json(None)
    assert accepts_json("*/*")
    assert accepts_json("application/json")
    assert accepts_json("application/vnd.api+json")
    assert accepts_json("text/html, application/json")
    assert not accepts_json("text/html")


async def test_cors_adds_headers() -> None:
    """Add CORS headers to ordinary responses."""
    app = build_app(
        CorsMiddleware,
        config={
            "http": {
                "cors": {
                    "allow_origins": ["https://example.com"],
                    "allow_methods": ["*"],
                    "allow_headers": ["*"],
                },
            },
        },
    )

    response = await request(
        app,
        "GET",
        "/ping",
        headers={"Origin": "https://example.com"},
    )

    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"] == "https://example.com"
    )


async def test_cors_handles_preflight() -> None:
    """Answer CORS preflight requests."""
    app = build_app(
        CorsMiddleware,
        config={"http": {"cors": {"allow_origins": ["*"]}}},
    )

    response = await request(
        app,
        "OPTIONS",
        "/ping",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"


async def test_cors_ignores_non_http_scopes() -> None:
    """Pass non-HTTP scopes straight through."""
    seen: list[str] = []

    def record(scope: Any, receive: Any, send: Any) -> None:
        seen.append(scope["type"])

    middleware = CorsMiddleware(AsgiStub(record))

    await middleware({"type": "lifespan"}, None, None)  # type: ignore[arg-type]

    assert seen == ["lifespan"]


class AsgiStub:
    """Tiny ASGI callable used by the middleware tests."""

    def __init__(self, callback: Any) -> None:
        """Store the callback."""
        self.callback = callback

    async def __call__(
        self,
        scope: Any,
        receive: Any,
        send: Any,
    ) -> None:
        """Invoke the callback."""
        self.callback(scope, receive, send)


async def test_profiling_adds_timing_header() -> None:
    """Append a Server-Timing header to responses."""
    app = build_app(
        ProfilingMiddleware,
        config={
            "http": {
                "profiling": {
                    "enabled": True,
                    "header": "Server-Timing",
                    "slow_request_ms": 0,
                },
            },
        },
    )

    response = await request(app, "GET", "/timed")

    assert response.status_code == 200
    assert response.headers["server-timing"].startswith("db;dur=1, app;dur=")


async def test_profiling_can_be_disabled() -> None:
    """Skip the timing header when profiling is disabled."""
    app = build_app(
        ProfilingMiddleware,
        config={"http": {"profiling": {"enabled": False}}},
    )

    response = await request(app, "GET", "/ping")

    assert "server-timing" not in response.headers


async def test_force_json_rejects_html_accept() -> None:
    """Reject requests asking for HTML pages."""
    app = build_app(ForceJsonMiddleware)

    response = await request(
        app,
        "GET",
        "/ping",
        headers={"Accept": "text/html"},
    )

    assert response.status_code == 406
    assert "application/json" in response.json()["message"]
    assert response.json()["code"] == "http_error"


async def test_force_json_rejects_non_json_body() -> None:
    """Reject bodies that are not JSON."""
    app = build_app(ForceJsonMiddleware)

    response = await request(
        app,
        "POST",
        "/echo",
        content="hello",
        headers={"Content-Type": "text/plain"},
    )

    assert response.status_code == 415
    assert response.json()["code"] == "http_error"


async def test_force_json_accepts_json_body() -> None:
    """Allow application/json request bodies."""
    app = build_app(ForceJsonMiddleware)

    response = await request(
        app,
        "POST",
        "/echo",
        json={"name": "Ada"},
    )

    assert response.status_code == 200


async def test_force_json_accepts_json_derived_body() -> None:
    """Allow structured JSON content types."""
    app = build_app(ForceJsonMiddleware)

    response = await request(
        app,
        "POST",
        "/echo",
        content="{}",
        headers={"Content-Type": "application/vnd.api+json"},
    )

    assert response.status_code == 200


async def test_force_json_ignores_docs() -> None:
    """Exempt documentation paths from JSON enforcement."""
    app = build_app(
        ForceJsonMiddleware,
        config={"http": {"json": {"ignore_paths": ["/docs"]}}},
    )

    response = await request(
        app,
        "GET",
        "/docs",
        headers={"Accept": "text/html"},
    )

    assert response.status_code == 200


async def test_force_json_skips_options() -> None:
    """Skip preflight requests."""
    app = build_app(ForceJsonMiddleware)

    response = await request(app, "OPTIONS", "/ping")

    assert response.status_code == 405


async def test_force_json_allows_bodyless_post() -> None:
    """Do not require a content type when there is no body."""
    app = build_app(ForceJsonMiddleware)

    response = await request(app, "POST", "/echo")

    assert response.status_code == 200


class FakeContainer:
    """Container stub returning a single session."""

    def __init__(self, session: AsyncSession) -> None:
        """Store the session to return."""
        self.session = session

    async def get(self, dependency: type[Any]) -> Any:
        """Return the rate limiter for ``RateLimiter``, else the session."""
        if dependency is RateLimiter:
            return SqlRateLimitRepository(self.session)
        return self.session


async def test_throttle_dependency_limits_requests(
    session: AsyncSession,
) -> None:
    """Raise once the configured limit is exceeded for a client."""
    app = FastAPI()
    app.state.config = Config(
        {
            "http": {
                "throttle": {"max_attempts": 2, "window_seconds": 60},
            },
        },
    )
    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/v1/login",
            "headers": [],
            "client": ("1.2.3.4", 1234),
            "app": app,
        },
    )
    request.state.dishka_container = FakeContainer(session)

    await throttle(request)
    await throttle(request)

    with pytest.raises(TooManyRequestsError):
        await throttle(request)
