"""Tests for application bootstrap."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.requests import Request

from cobalt.bootstrap import create_container
from cobalt.bootstrap.app import Application, create_app, health_check
from cobalt.bootstrap.providers import PROVIDERS
from cobalt.config import Config

if TYPE_CHECKING:
    from fastapi import FastAPI


class FakeConnection:
    """Connection stub that accepts any statement."""

    async def __aenter__(self) -> FakeConnection:
        """Enter the connection context."""
        return self

    async def __aexit__(self, *args: object) -> None:
        """Leave the connection context."""
        return

    async def execute(self, statement: object) -> None:
        """Accept the statement without running it."""
        return


class FakeEngine:
    """Engine stub that connects or fails on demand."""

    def __init__(self, fail: bool = False) -> None:
        """Store whether connecting should fail."""
        self.fail = fail

    def connect(self) -> FakeConnection:
        """Return a fake connection or raise when unavailable."""
        if self.fail:
            raise OSError("down")
        return FakeConnection()


class FakeContainer:
    """Container stub returning a single engine."""

    def __init__(self, engine: FakeEngine) -> None:
        """Store the engine to return."""
        self.engine = engine

    async def get(self, dependency: object) -> FakeEngine:
        """Return the stored engine."""
        return self.engine


def health_request(engine: FakeEngine) -> Request:
    """Build a health request bound to a fake container."""
    app = SimpleNamespace(
        state=SimpleNamespace(container=FakeContainer(engine)),
    )
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/health",
            "headers": [],
            "app": app,
        },
    )


async def test_health_check() -> None:
    """Report healthy when the database answers."""
    assert await health_check(health_request(FakeEngine())) == {
        "status": "ok",
    }


async def test_health_check_reports_unavailable_database() -> None:
    """Report unavailable when the database cannot be reached."""
    with pytest.raises(HTTPException) as raised:
        await health_check(health_request(FakeEngine(fail=True)))

    assert raised.value.status_code == 503


def test_configure_accepts_custom_config() -> None:
    """Use a supplied configuration repository."""
    config = Config({"app": {"name": "Custom"}})

    application = Application.configure(config)

    assert application.config is config


def test_configure_loads_default_config() -> None:
    """Load the YAML configuration when none is supplied."""
    application = Application.configure()

    assert application.config.get("app.name") == "Cobalt"


def test_builder_methods_are_fluent() -> None:
    """Return the builder from every configuration method."""
    application = Application.configure()

    assert application.with_providers() is application
    assert application.with_routing() is application
    assert application.with_middleware() is application
    assert application.with_exceptions({}) is application


def test_create_without_routes_or_health() -> None:
    """Build an application with no routers and no health route."""
    app = Application.configure().with_routing(api=None, health=None).create()

    paths = {getattr(route, "path", None) for route in app.routes}
    assert "/up" not in paths
    asyncio.run(app.state.container.close())


def test_with_routing_accepts_a_single_health_path() -> None:
    """Accept one health path as a convenience."""
    app = (
        Application.configure()
        .with_routing(api=None, health="/health")
        .create()
    )

    paths = {getattr(route, "path", None) for route in app.routes}
    assert "/health" in paths
    asyncio.run(app.state.container.close())


def test_create_app_serves_health_checks(application: FastAPI) -> None:
    """Serve both health endpoints with database readiness."""
    with TestClient(application) as client:
        responses = [client.get("/health"), client.get("/up")]

    assert all(response.status_code == 200 for response in responses)
    assert all(response.json() == {"status": "ok"} for response in responses)


def test_create_app_exposes_api_routes() -> None:
    """Expose the versioned API in the OpenAPI document."""
    app = create_app()

    paths = app.openapi()["paths"]

    assert "/v1/login" in paths
    assert "/v1/models" in paths
    assert "/v1/users" in paths


async def test_create_container_resolves_config() -> None:
    """Build a container that can resolve application services."""
    container = create_container()
    try:
        async with container() as request:
            config = await request.get(Config)
            assert config.get("app.name") == "Cobalt"
    finally:
        await container.close()


def test_providers_are_registered() -> None:
    """Register every application provider."""
    names = {provider.__name__ for provider in PROVIDERS}

    assert names == {
        "AiServiceProvider",
        "AppServiceProvider",
        "AuthServiceProvider",
        "BroadcastingServiceProvider",
        "CacheServiceProvider",
        "DatabaseServiceProvider",
        "EventServiceProvider",
        "LoggingServiceProvider",
        "MailServiceProvider",
        "NotificationServiceProvider",
        "QueueServiceProvider",
    }
