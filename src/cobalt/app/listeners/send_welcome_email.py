"""Welcome email listener."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.mailer import Mailer  # noqa: TC001 - Dishka reads it
from cobalt.app.events.user_registered import UserRegistered
from cobalt.app.mail.welcome import WelcomeMail

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


class SendWelcomeEmail:
    """Send a welcome email when a user registers."""

    def __init__(self, mailer: Mailer) -> None:
        """Store the mailer."""
        self.mailer = mailer

    async def handle(self, event: Event) -> None:
        """Send the welcome message for a registration event."""
        if not isinstance(event, UserRegistered):
            return
        await self.mailer.send(
            WelcomeMail.for_user(name=event.name, email=event.email),
        )
