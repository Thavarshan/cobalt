"""Account deleted email listener.

This module implements the account deleted email listener.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.job_dispatcher import (  # noqa: TC001 - Dishka reads it
    JobDispatcher,
)
from cobalt.app.contracts.listener import EventListener
from cobalt.app.events.user_deleted import UserDeleted
from cobalt.app.jobs.send_account_deleted_email import (
    SendAccountDeletedEmailJob,
)

if TYPE_CHECKING:
    from cobalt.app.events.event import Event


class SendAccountDeletedEmail(EventListener):
    """Queue an email when a user is deleted.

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
        """Queue the account-deletion message.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, UserDeleted):
            return
        await self.jobs.dispatch(
            SendAccountDeletedEmailJob(
                name=event.name,
                email=event.email,
            ),
        )
