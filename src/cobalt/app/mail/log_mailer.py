"""Logging mailer."""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from cobalt.app.contracts.mailer import Mailer

if TYPE_CHECKING:
    from cobalt.app.mail.message import MailMessage

logger = structlog.get_logger(__name__)


class LogMailer(Mailer):
    """Write mail messages to the application log."""

    async def send(self, message: MailMessage) -> None:
        """Log ``message`` instead of sending it externally."""
        logger.info(
            "mail_sent",
            to=message.to,
            subject=message.subject,
            body=message.body,
        )
