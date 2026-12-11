"""Tests for HTTP middleware."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import httpx
from fastapi import FastAPI
from starlette.responses import JSONResponse

from cobalt.app.http.middleware.cors import CorsMiddleware
from cobalt.app.http.middleware.force_json import (
    ForceJsonMiddleware,
    accepts_json,
    is_json_content_type,
)
from cobalt.app.http.middleware.profiling import ProfilingMiddleware
from cobalt.app.http.middleware.throttle import ThrottleMiddleware
from cobalt.app.support.path import matches_path
from cobalt.config import Config

if TYPE_CHECKING:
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
    middleware = CorsMiddleware(
        AsgiStub(lambda scope, receive, send: seen.append(scope["type"])),
    )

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


async def test_throttle_limits_configured_paths() -> None:
    """Reject clients that exceed the limit on configured paths."""
    app = build_app(
        ThrottleMiddleware,
        config={
            "http": {
                "throttle": {
                    "max_attempts": 2,
                    "window_seconds": 60,
                    "paths": ["/echo"],
                },
            },
        },
    )

    first = await request(app, "POST", "/echo", json={})
    second = await request(app, "POST", "/echo", json={})
    third = await request(app, "POST", "/echo", json={})

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert third.json()["code"] == "too_many_requests"


async def test_throttle_ignores_unconfigured_paths() -> None:
    """Do not limit paths outside the throttle configuration."""
    app = build_app(
        ThrottleMiddleware,
        config={
            "http": {
                "throttle": {
                    "max_attempts": 1,
                    "window_seconds": 60,
                    "paths": ["/echo"],
                },
            },
        },
    )

    for _ in range(3):
        response = await request(app, "GET", "/ping")
        assert response.status_code == 200


async def test_throttle_expires_old_hits() -> None:
    """Forget hits that fall outside the configured window."""
    app = build_app(
        ThrottleMiddleware,
        config={
            "http": {
                "throttle": {
                    "max_attempts": 1,
                    "window_seconds": 0,
                    "paths": ["/echo"],
                },
            },
        },
    )

    for _ in range(3):
        response = await request(app, "POST", "/echo", json={})
        assert response.status_code == 200
