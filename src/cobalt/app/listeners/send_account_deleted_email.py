"""Account deleted email listener."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.mailer import Mailer  # noqa: TC001 - Dishka reads it
from cobalt.app.events.user_deleted import UserDeleted
from cobalt.app.mail.account_deleted import AccountDeletedMail

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


class SendAccountDeletedEmail:
    """Send an email when a user is deleted."""

    def __init__(self, mailer: Mailer) -> None:
        """Store the mailer."""
        self.mailer = mailer

    async def handle(self, event: Event) -> None:
        """Send the account-deletion message."""
        if not isinstance(event, UserDeleted):
            return
        await self.mailer.send(
            AccountDeletedMail.for_user(
                name=event.name,
                email=event.email,
            ),
        )
