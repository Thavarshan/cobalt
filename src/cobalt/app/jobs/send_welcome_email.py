"""Welcome email job."""

from cobalt.app.contracts.mailer import Mailer
from cobalt.app.jobs.job import Job
from cobalt.app.mail.welcome import WelcomeMail


class SendWelcomeEmailJob(Job):
    """Queue the welcome email sent after registration."""

    queue = "mail"
    tries = 3
    backoff = (5.0, 30.0, 120.0)

    name: str
    email: str

    async def handle(  # type: ignore[override]
        self,
        mailer: Mailer,
    ) -> None:
        """Deliver the welcome message."""
        await mailer.send(
            WelcomeMail.for_user(name=self.name, email=self.email),
        )
