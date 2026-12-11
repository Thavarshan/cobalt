"""Account deleted mail."""

from __future__ import annotations

from dataclasses import dataclass

from cobalt.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class AccountDeletedMail(MailMessage):
    """Message sent after an account deletion."""

    @classmethod
    def for_user(cls, *, name: str, email: str) -> AccountDeletedMail:
        """Build an account-deletion message."""
        return cls(
            to=email,
            subject="Your Cobalt account was deleted",
            body=f"Hi {name}, your account has been deleted.",
        )
