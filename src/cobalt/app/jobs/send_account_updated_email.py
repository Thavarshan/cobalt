"""Account updated email job.

This module implements the account updated email job.
"""

from cobalt.app.contracts.mailer import Mailer
from cobalt.app.jobs.job import Job
from cobalt.app.mail.account_updated import AccountUpdatedMail


class SendAccountUpdatedEmailJob(Job):
    """Queue the email sent after an account update.

    Attributes:
        name: Name of the record.
        email: Email address.
    """

    queue = "mail"
    tries = 3
    backoff = (5.0, 30.0, 120.0)

    name: str
    email: str

    async def handle(  # type: ignore[override]
        self,
        mailer: Mailer,
    ) -> None:
        """Deliver the account-update message.

        Args:
            mailer: Mailer implementation.
        """
        await mailer.send(
            AccountUpdatedMail.for_user(name=self.name, email=self.email),
        )
