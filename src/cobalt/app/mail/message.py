"""Base mail message.

This module implements the base mail message.
"""

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class MailMessage:
    """A plain-text mail message.

    Attributes:
        to: To.
        subject: Subject.
        body: Body.
    """

    to: str
    subject: str
    body: str
