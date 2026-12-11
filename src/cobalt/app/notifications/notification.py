"""Base notification."""

from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class Notification:
    """A notification delivered to a user."""

    recipient: str
    message: str
