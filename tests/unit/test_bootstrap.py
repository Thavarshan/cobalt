"""Tests for application bootstrap."""

import asyncio

from fastapi.testclient import TestClient

from cobalt.bootstrap import create_container
from cobalt.bootstrap.app import Application, create_app, health_check
from cobalt.bootstrap.providers import PROVIDERS
from cobalt.config import Config


async def test_health_check() -> None:
    """Report a healthy application."""
    assert await health_check() == {"status": "ok"}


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


def test_create_app_serves_health_check() -> None:
    """Build the default app and serve its health endpoint."""
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/up")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_app_exposes_api_routes() -> None:
    """Expose the versioned API in the OpenAPI document."""
    app = create_app()

    paths = app.openapi()["paths"]

    assert "/api/v1/login" in paths
    assert "/api/v1/users" in paths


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
        "AppServiceProvider",
        "DatabaseServiceProvider",
        "AuthServiceProvider",
        "EventServiceProvider",
    }
