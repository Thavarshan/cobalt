"""Mail service provider.

This module implements the mail service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from dishka import Provider, Scope, provide

from cobalt.app.contracts.mailer import Mailer
from cobalt.app.mail import LogMailer, ResendMailer
from cobalt.config import Config


class MailServiceProvider(Provider):
    """Bind the configured mail transport.

    The configured mail transport is bound.
    """

    @provide(scope=Scope.APP)
    def mailer(self, config: Config) -> Mailer:
        """Provide the configured mail transport.

        Args:
            config: Application configuration.

        Returns:
            The configured mail transport.
        """
        if config.get_str("mail.default", "resend").lower() == "log":
            return LogMailer()

        return ResendMailer(
            api_key=config.get_str("mail.resend.api_key"),
            sender=config.get_str(
                "mail.from",
                "Cobalt <noreply@example.com>",
            ),
            base_url=config.get_str(
                "mail.resend.base_url",
                "https://api.resend.com",
            ),
        )
