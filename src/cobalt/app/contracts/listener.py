"""Event listener contract."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


@runtime_checkable
class EventListener(Protocol):
    """Handle a domain event."""

    async def handle(self, event: Event) -> None:
        """React to ``event``."""
