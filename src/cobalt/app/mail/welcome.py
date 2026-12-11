"""Welcome mail.

This module implements the welcome mail.
"""

from __future__ import annotations

from dataclasses import dataclass

from cobalt.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class WelcomeMail(MailMessage):
    """Welcome message sent after registration.

    This class is the welcome message sent after registration.
    """

    @classmethod
    def for_user(cls, *, name: str, email: str) -> WelcomeMail:
        """Build a welcome message for ``name`` and ``email``.

        Args:
            name: Name of the record.
            email: Email address.

        Returns:
            A welcome message for ``name`` and ``email``.
        """
        return cls(
            to=email,
            subject="Welcome to Cobalt",
            body=f"Hi {name}, welcome to Cobalt.",
        )
