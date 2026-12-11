"""Broadcaster contract."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


@runtime_checkable
class Broadcaster(Protocol):
    """Broadcast domain events to realtime channels."""

    async def broadcast(self, channel: str, event: Event) -> None:
        """Publish ``event`` on ``channel``."""
