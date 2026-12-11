"""Account changed notification."""

from __future__ import annotations

from dataclasses import dataclass

from cobalt.app.notifications.notification import Notification


@dataclass(frozen=True, kw_only=True)
class AccountChangedNotification(Notification):
    """Notification describing a user account change."""

    @classmethod
    def for_user(
        cls,
        *,
        email: str,
        message: str,
    ) -> AccountChangedNotification:
        """Build an account-change notification."""
        return cls(recipient=email, message=message)
