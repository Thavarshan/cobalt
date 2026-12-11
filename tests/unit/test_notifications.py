"""Tests for notifications and the logging notifier."""

from structlog.testing import capture_logs

from cobalt.app.notifications import (
    AccountChangedNotification,
    LogNotifier,
    Notification,
)


def test_account_changed_factory() -> None:
    """Build a notification addressed to the user."""
    notification = AccountChangedNotification.for_user(
        email="ada@example.com",
        message="Updated.",
    )

    assert notification.recipient == "ada@example.com"
    assert notification.message == "Updated."


async def test_log_notifier_writes_a_log_entry() -> None:
    """Log the notification instead of delivering it externally."""
    notification = Notification(
        recipient="ada@example.com",
        message="Hello",
    )

    with capture_logs() as logs:
        await LogNotifier().notify(notification)

    assert logs[0]["event"] == "notification_sent"
    assert logs[0]["recipient"] == "ada@example.com"
