"""Logging notifier."""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from cobalt.app.contracts.notifier import Notifier

if TYPE_CHECKING:
    from cobalt.app.notifications.notification import Notification

logger = structlog.get_logger(__name__)


class LogNotifier(Notifier):
    """Write notifications to the application log."""

    async def notify(self, notification: Notification) -> None:
        """Log ``notification`` instead of delivering it externally."""
        logger.info(
            "notification_sent",
            recipient=notification.recipient,
            message=notification.message,
        )
