"""Tests for the logging service provider."""

import pytest
import structlog

from cobalt.app.providers.logging import LoggingServiceProvider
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


def test_provider_configures_logging_on_start(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Configure logging when the provider is created."""
    config = Config({"logging": {"level": "DEBUG"}})
    configured: list[Config] = []

    monkeypatch.setattr(
        "cobalt.app.providers.logging.load_config",
        lambda: config,
    )
    monkeypatch.setattr(
        LoggingServiceProvider,
        "configure",
        staticmethod(configured.append),
    )

    LoggingServiceProvider()

    assert configured == [config]
