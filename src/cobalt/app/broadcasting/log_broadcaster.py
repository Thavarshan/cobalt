"""Logging broadcaster."""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    from cobalt.app.events.event import Event

logger = structlog.get_logger(__name__)


class LogBroadcaster:
    """Write broadcast events to the application log."""

    async def broadcast(self, channel: str, event: Event) -> None:
        """Log ``event`` for ``channel``."""
        logger.info(
            "event_broadcast",
            channel=channel,
            event_name=event.event_name,
        )
