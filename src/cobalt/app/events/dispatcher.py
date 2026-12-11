"""Synchronous event dispatcher.

This module implements the synchronous event dispatcher.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.event_dispatcher import EventDispatcher

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from cobalt.app.contracts.listener import EventListener
    from cobalt.app.events.event import Event


class SyncEventDispatcher(EventDispatcher):
    """Dispatch events to listeners in registration order.

    Attributes:
        listeners: Mapping supplied by the caller.
    """

    def __init__(
        self,
        listeners: Mapping[type[Event], Sequence[EventListener]],
    ) -> None:
        """Store the event-to-listener map.

        Args:
            listeners: Mapping supplied by the caller.
        """
        self._listeners = {
            event: tuple(event_listeners)
            for event, event_listeners in listeners.items()
        }

    async def dispatch(self, event: Event) -> None:
        """Send ``event`` to every interested listener.

        Args:
            event: Event being handled.
        """
        for listener in self._listeners.get(type(event), ()):
            await listener.handle(event)
