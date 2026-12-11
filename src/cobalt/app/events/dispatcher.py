"""Synchronous event dispatcher."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from cobalt.app.contracts.listener import EventListener
    from cobalt.app.events.event import Event


class SyncEventDispatcher:
    """Dispatch events to listeners in registration order."""

    def __init__(
        self,
        listeners: Mapping[type[Event], Sequence[EventListener]],
    ) -> None:
        """Store the event-to-listener map."""
        self._listeners = {
            event: tuple(event_listeners)
            for event, event_listeners in listeners.items()
        }

    async def dispatch(self, event: Event) -> None:
        """Send ``event`` to every interested listener."""
        for listener in self._listeners.get(type(event), ()):
            await listener.handle(event)
