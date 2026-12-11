"""Notification contract."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from cobalt.app.notifications.notification import Notification


@runtime_checkable
class Notifier(Protocol):
    """Deliver user notifications."""

    async def notify(self, notification: Notification) -> None:
        """Deliver ``notification``."""
