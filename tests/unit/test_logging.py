"""Tests for the logging service provider."""

import asyncio

import pytest
import structlog

from cobalt.app.providers.logging import LoggingServiceProvider
from cobalt.bootstrap import create_container
from cobalt.config import Config


def test_configure_uses_json_renderer() -> None:
    """Render structured JSON when configured."""
    LoggingServiceProvider.configure(
        Config({"logging": {"level": "DEBUG", "json": True}}),
    )

    processors = structlog.get_config()["processors"]

    assert isinstance(
        processors[-1],
        structlog.processors.JSONRenderer,
    )


def test_configure_uses_console_renderer() -> None:
    """Render console output and fall back to INFO for unknown levels."""
    LoggingServiceProvider.configure(
        Config({"logging": {"level": "not-a-level", "json": False}}),
    )

    processors = structlog.get_config()["processors"]

    assert isinstance(processors[-1], structlog.dev.ConsoleRenderer)


def test_create_container_configures_logging(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Configure logging when the container is created."""
    configured: list[Config] = []
    monkeypatch.setattr(
        LoggingServiceProvider,
        "configure",
        staticmethod(configured.append),
    )

    container = create_container()
    asyncio.run(container.close())

    assert len(configured) == 1
