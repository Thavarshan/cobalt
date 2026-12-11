"""Application bootstrap.

The container factory lives here, like Laravel's framework container,
while ``bootstrap/app.py`` and ``bootstrap/providers.py`` mirror the
Laravel bootstrap files of the same name.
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
