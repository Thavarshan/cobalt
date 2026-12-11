"""User event logger listener.

This module implements the user event logger listener.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from cobalt.app.contracts.listener import EventListener
from cobalt.app.events.user_authenticated import UserAuthenticated
from cobalt.app.events.user_deleted import UserDeleted
from cobalt.app.events.user_logged_out import UserLoggedOut
from cobalt.app.events.user_registered import UserRegistered
from cobalt.app.events.user_updated import UserUpdated

if TYPE_CHECKING:
    from cobalt.app.events.event import Event

logger = structlog.get_logger(__name__)


class LogUserEvent(EventListener):
    """Log every user lifecycle event.

    The every user lifecycle event is logged.
    """

    async def handle(self, event: Event) -> None:
        """Write the event to the application log.

        Args:
            event: Event being handled.
        """
        if not isinstance(
            event,
            (
                UserRegistered,
                UserUpdated,
                UserDeleted,
                UserAuthenticated,
                UserLoggedOut,
            ),
        ):
            return
        logger.info(
            "user_event",
            event_name=event.event_name,
            user_id=event.user_id,
        )
