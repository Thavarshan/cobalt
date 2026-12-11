"""Account change notification listener.

This module implements the account change notification listener.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.listener import EventListener
from cobalt.app.contracts.notifier import (
    Notifier,  # noqa: TC001 - Dishka reads it
)
from cobalt.app.events.user_deleted import UserDeleted
from cobalt.app.events.user_registered import UserRegistered
from cobalt.app.events.user_updated import UserUpdated
from cobalt.app.notifications.account_changed import AccountChangedNotification

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


class NotifyAccountChange(EventListener):
    """Send an in-app notification for account changes.

    Attributes:
        notifier: Account-change notifier.
    """

    def __init__(self, notifier: Notifier) -> None:
        """Store the notifier.

        Args:
            notifier: Account-change notifier.
        """
        self.notifier = notifier

    async def handle(self, event: Event) -> None:
        """Deliver a notification describing the account change.

        Args:
            event: Event being handled.
        """
        if isinstance(event, UserRegistered):
            message = "Welcome to Cobalt."
        elif isinstance(event, UserUpdated):
            message = "Your account details were updated."
        elif isinstance(event, UserDeleted):
            message = "Your account was deleted."
        else:
            return
        await self.notifier.notify(
            AccountChangedNotification.for_user(
                email=event.email,
                message=message,
            ),
        )
