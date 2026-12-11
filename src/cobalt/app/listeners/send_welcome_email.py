"""Welcome email listener.

This module implements the welcome email listener.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.job_dispatcher import (  # noqa: TC001 - Dishka reads it
    JobDispatcher,
)
from cobalt.app.contracts.listener import EventListener
from cobalt.app.events.user_registered import UserRegistered
from cobalt.app.jobs.send_welcome_email import SendWelcomeEmailJob

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


class SendWelcomeEmail(EventListener):
    """Queue a welcome email when a user registers.

    Attributes:
        jobs: Jobs to dispatch.
    """

    def __init__(self, jobs: JobDispatcher) -> None:
        """Store the job dispatcher.

        Args:
            jobs: Jobs to dispatch.
        """
        self.jobs = jobs

    async def handle(self, event: Event) -> None:
        """Queue the welcome message for a registration event.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, UserRegistered):
            return
        await self.jobs.dispatch(
            SendWelcomeEmailJob(name=event.name, email=event.email),
        )
