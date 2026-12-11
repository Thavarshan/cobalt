"""Account updated email listener."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.job_dispatcher import (  # noqa: TC001 - Dishka reads it
    JobDispatcher,
)
from cobalt.app.contracts.listener import EventListener
from cobalt.app.events.user_updated import UserUpdated
from cobalt.app.jobs.send_account_updated_email import (
    SendAccountUpdatedEmailJob,
)

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


class SendAccountUpdatedEmail(EventListener):
    """Queue an email when a user profile changes."""

    def __init__(self, jobs: JobDispatcher) -> None:
        """Store the job dispatcher."""
        self.jobs = jobs

    async def handle(self, event: Event) -> None:
        """Queue the account-update message."""
        if not isinstance(event, UserUpdated):
            return
        await self.jobs.dispatch(
            SendAccountUpdatedEmailJob(
                name=event.name,
                email=event.email,
            ),
        )
