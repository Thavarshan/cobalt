"""Event dispatch concern for services."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cobalt.app.contracts.event_dispatcher import EventDispatcher
    from cobalt.app.events.event import Event


class DispatchesEvents:
    """Give a service a single place to emit domain events."""

    events: EventDispatcher

    async def dispatch(self, event: Event) -> None:
        """Dispatch ``event`` through the configured dispatcher."""
        await self.events.dispatch(event)
