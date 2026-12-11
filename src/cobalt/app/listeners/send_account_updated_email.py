"""Account updated email listener."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.mailer import Mailer  # noqa: TC001 - Dishka reads it
from cobalt.app.events.user_updated import UserUpdated
from cobalt.app.mail.account_updated import AccountUpdatedMail

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


class SendAccountUpdatedEmail:
    """Send an email when a user profile changes."""

    def __init__(self, mailer: Mailer) -> None:
        """Store the mailer."""
        self.mailer = mailer

    async def handle(self, event: Event) -> None:
        """Send the account-update message."""
        if not isinstance(event, UserUpdated):
            return
        await self.mailer.send(
            AccountUpdatedMail.for_user(
                name=event.name,
                email=event.email,
            ),
        )
