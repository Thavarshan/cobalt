"""Account updated email job."""

from cobalt.app.contracts.mailer import Mailer
from cobalt.app.jobs.job import Job
from cobalt.app.mail.account_updated import AccountUpdatedMail


class SendAccountUpdatedEmailJob(Job):
    """Queue the email sent after an account update."""

    queue = "mail"

    name: str
    email: str

    async def handle(  # type: ignore[override]
        self,
        mailer: Mailer,
    ) -> None:
        """Deliver the account-update message."""
        await mailer.send(
            AccountUpdatedMail.for_user(name=self.name, email=self.email),
        )
