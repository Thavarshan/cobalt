"""Account updated mail."""

from __future__ import annotations

from dataclasses import dataclass

from cobalt.app.mail.message import MailMessage


@dataclass(frozen=True, kw_only=True)
class AccountUpdatedMail(MailMessage):
    """Message sent after an account update."""

    @classmethod
    def for_user(cls, *, name: str, email: str) -> AccountUpdatedMail:
        """Build an account-update message."""
        return cls(
            to=email,
            subject="Your Cobalt account was updated",
            body=f"Hi {name}, your account details were updated.",
        )
