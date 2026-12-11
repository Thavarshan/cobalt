"""Application bootstrap.

The container factory lives here so every entry point shares one
composition root, while ``bootstrap/app.py`` and
``bootstrap/providers.py`` keep startup concerns separate.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dishka import AsyncContainer, make_async_container
from dishka.integrations.fastapi import FastapiProvider

from cobalt.app.providers.logging import LoggingServiceProvider
from cobalt.bootstrap.providers import PROVIDERS
from cobalt.config import load_config

if TYPE_CHECKING:
    from dishka import Provider


def create_container(*providers: Provider) -> AsyncContainer:
    """Build the application's Dishka container.

    Args:
        providers: Provider instances to register.

    Returns:
        The application's Dishka container.
    """
    LoggingServiceProvider.configure(load_config())
    return make_async_container(
        *(provider() for provider in PROVIDERS),
        *providers,
        FastapiProvider(),
    )


__all__ = ["create_container"]
