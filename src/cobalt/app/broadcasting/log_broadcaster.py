"""Logging broadcaster.

This module implements the logging broadcaster.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from cobalt.app.contracts.broadcaster import Broadcaster

if TYPE_CHECKING:
    from cobalt.app.events.event import Event

logger = structlog.get_logger(__name__)


class LogBroadcaster(Broadcaster):
    """Write broadcast events to the application log.

    This class writes broadcast events to the application log.
    """

    async def broadcast(self, channel: str, event: Event) -> None:
        """Log ``event`` for ``channel``.

        Args:
            channel: Broadcast channel name.
            event: Event being handled.
        """
        logger.info(
            "event_broadcast",
            channel=channel,
            event_name=event.event_name,
        )
