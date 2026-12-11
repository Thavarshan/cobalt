"""Tests for domain event listeners."""

from cobalt.app.events import (
    Event,
    UserAuthenticated,
    UserDeleted,
    UserRegistered,
    UserUpdated,
)
from cobalt.app.listeners import (
    BroadcastUserEvent,
    LogUserEvent,
    NotifyAccountChange,
    SendAccountDeletedEmail,
    SendAccountUpdatedEmail,
    SendWelcomeEmail,
)
from cobalt.app.mail import (
    AccountDeletedMail,
    AccountUpdatedMail,
    WelcomeMail,
)
from cobalt.app.notifications import AccountChangedNotification
from tests.unit.fakes import (
    RecordingBroadcaster,
    RecordingMailer,
    RecordingNotifier,
)

REGISTERED = UserRegistered(
    user_id=1,
    name="Ada",
    email="ada@example.com",
)
UPDATED = UserUpdated(user_id=1, name="Ada", email="ada@example.com")
DELETED = UserDeleted(user_id=1, name="Ada", email="ada@example.com")
AUTHENTICATED = UserAuthenticated(user_id=1, email="ada@example.com")


async def test_welcome_email_listener() -> None:
    """Send a welcome email for registrations only."""
    mailer = RecordingMailer()
    listener = SendWelcomeEmail(mailer)

    await listener.handle(REGISTERED)
    await listener.handle(UPDATED)

    assert len(mailer.messages) == 1
    assert isinstance(mailer.messages[0], WelcomeMail)
    assert mailer.messages[0].to == "ada@example.com"


async def test_account_updated_email_listener() -> None:
    """Send an account-update email for updates only."""
    mailer = RecordingMailer()
    listener = SendAccountUpdatedEmail(mailer)

    await listener.handle(UPDATED)
    await listener.handle(REGISTERED)

    assert len(mailer.messages) == 1
    assert isinstance(mailer.messages[0], AccountUpdatedMail)


async def test_account_deleted_email_listener() -> None:
    """Send an account-deletion email for deletions only."""
    mailer = RecordingMailer()
    listener = SendAccountDeletedEmail(mailer)

    await listener.handle(DELETED)
    await listener.handle(UPDATED)

    assert len(mailer.messages) == 1
    assert isinstance(mailer.messages[0], AccountDeletedMail)


async def test_notification_listener_handles_account_lifecycle() -> None:
    """Notify the user for every account change."""
    notifier = RecordingNotifier()
    listener = NotifyAccountChange(notifier)

    await listener.handle(REGISTERED)
    await listener.handle(UPDATED)
    await listener.handle(DELETED)
    await listener.handle(AUTHENTICATED)

    assert len(notifier.notifications) == 3
    assert all(
        isinstance(item, AccountChangedNotification)
        for item in notifier.notifications
    )
    assert notifier.notifications[0].message == "Welcome to Cobalt."


async def test_broadcast_listener_handles_account_lifecycle() -> None:
    """Broadcast account lifecycle events to the users channel."""
    broadcaster = RecordingBroadcaster()
    listener = BroadcastUserEvent(broadcaster)

    await listener.handle(REGISTERED)
    await listener.handle(AUTHENTICATED)

    assert broadcaster.broadcasts == [("users", REGISTERED)]


async def test_log_listener_handles_every_user_event() -> None:
    """Log every supported user event without raising."""
    listener = LogUserEvent()

    await listener.handle(REGISTERED)
    await listener.handle(UPDATED)
    await listener.handle(DELETED)
    await listener.handle(AUTHENTICATED)
    await listener.handle(Event())
