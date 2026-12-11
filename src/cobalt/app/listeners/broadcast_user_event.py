"""User event broadcaster.

This module implements the user event broadcaster.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.broadcaster import (  # noqa: TC001 - Dishka reads it
    Broadcaster,
)
from cobalt.app.contracts.listener import EventListener
from cobalt.app.events.user_deleted import UserDeleted
from cobalt.app.events.user_registered import UserRegistered
from cobalt.app.events.user_updated import UserUpdated

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


class BroadcastUserEvent(EventListener):
    """Broadcast user lifecycle events to the ``users`` channel.

    Attributes:
        broadcaster: Event broadcaster.
    """

    def __init__(self, broadcaster: Broadcaster) -> None:
        """Store the broadcaster.

        Args:
            broadcaster: Event broadcaster.
        """
        self.broadcaster = broadcaster

    async def handle(self, event: Event) -> None:
        """Broadcast account lifecycle events.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, (UserRegistered, UserUpdated, UserDeleted)):
            return
        await self.broadcaster.broadcast("users", event)
