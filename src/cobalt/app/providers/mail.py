"""Mail service provider."""

import os

from dishka import Provider, Scope, provide

from cobalt.app.contracts.mailer import Mailer
from cobalt.app.mail import LogMailer, ResendMailer
from cobalt.config import Config


class MailServiceProvider(Provider):
    """Bind the configured mail transport."""

    @provide(scope=Scope.APP)
    def mailer(self, config: Config) -> Mailer:
        """Provide the configured mail transport."""
        if str(config.get("mail.default", "resend")).lower() == "log":
            return LogMailer()

        api_key = os.getenv("RESEND_API_KEY") or str(
            config.get("mail.resend.api_key", ""),
        )
        sender = os.getenv("MAIL_FROM") or str(
            config.get("mail.from", "Cobalt <noreply@example.com>"),
        )
        return ResendMailer(
            api_key=api_key,
            sender=sender,
            base_url=str(
                config.get(
                    "mail.resend.base_url",
                    "https://api.resend.com",
                ),
            ),
        )
