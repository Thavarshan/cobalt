"""Base mail message."""

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class MailMessage:
    """A plain-text mail message."""

    to: str
    subject: str
    body: str
