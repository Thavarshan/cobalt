"""Account deleted email job."""

from cobalt.app.contracts.mailer import Mailer
from cobalt.app.jobs.job import Job
from cobalt.app.mail.account_deleted import AccountDeletedMail


class SendAccountDeletedEmailJob(Job):
    """Queue the email sent after an account deletion."""

    queue = "mail"
    tries = 3
    backoff = (5.0, 30.0, 120.0)

    name: str
    email: str

    async def handle(  # type: ignore[override]
        self,
        mailer: Mailer,
    ) -> None:
        """Deliver the account-deletion message."""
        await mailer.send(
            AccountDeletedMail.for_user(name=self.name, email=self.email),
        )
