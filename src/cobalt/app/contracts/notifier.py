"""Notification contract.

This module implements the notification contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from cobalt.app.notifications.notification import Notification


@runtime_checkable
class Notifier(Protocol):
    """Deliver user notifications.

    Implementations of this protocol provide these operations.
    """

    async def notify(self, notification: Notification) -> None:
        """Deliver ``notification``.

        Args:
            notification: Notification supplied by the caller.
        """
        ...
