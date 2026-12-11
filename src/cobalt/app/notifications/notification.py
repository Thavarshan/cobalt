"""Base notification.

This module implements the base notification.
"""

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class Notification:
    """A notification delivered to a user.

    Attributes:
        recipient: Recipient.
        message: Message text.
    """

    recipient: str
    message: str
