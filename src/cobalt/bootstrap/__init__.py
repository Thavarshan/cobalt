"""Application bootstrap.

The container factory lives here so every entry point shares one
composition root, while ``bootstrap/app.py`` and
``bootstrap/providers.py`` keep startup concerns separate.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from dishka import AsyncContainer, make_async_container
from dishka.integrations.fastapi import FastapiProvider

from cobalt.bootstrap.providers import PROVIDERS

if TYPE_CHECKING:
    from dishka import Provider


def create_container(*providers: Provider) -> AsyncContainer:
    """Build the application's Dishka container."""
    return make_async_container(
        *(provider() for provider in PROVIDERS),
        *providers,
        FastapiProvider(),
    )


__all__ = ["create_container"]
