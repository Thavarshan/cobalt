"""Tests for domain event listeners."""

from cobalt.app.events import (
    Event,
    UserAuthenticated,
    UserDeleted,
    UserRegistered,
    UserUpdated,
)
from cobalt.app.jobs import (
    SendAccountDeletedEmailJob,
    SendAccountUpdatedEmailJob,
    SendWelcomeEmailJob,
)
from cobalt.app.listeners import (
    BroadcastUserEvent,
    LogUserEvent,
    NotifyAccountChange,
    SendAccountDeletedEmail,
    SendAccountUpdatedEmail,
    SendWelcomeEmail,
)
from cobalt.app.notifications import AccountChangedNotification
from tests.unit.fakes import (
    RecordingBroadcaster,
    RecordingJobDispatcher,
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
    """Queue a welcome email for registrations only."""
    jobs = RecordingJobDispatcher()
    listener = SendWelcomeEmail(jobs)

    await listener.handle(REGISTERED)
    await listener.handle(UPDATED)

    assert len(jobs.jobs) == 1
    job, delay = jobs.jobs[0]
    assert isinstance(job, SendWelcomeEmailJob)
    assert job.email == "ada@example.com"
    assert delay == 0.0


async def test_account_updated_email_listener() -> None:
    """Queue an account-update email for updates only."""
    jobs = RecordingJobDispatcher()
    listener = SendAccountUpdatedEmail(jobs)

    await listener.handle(UPDATED)
    await listener.handle(REGISTERED)

    assert len(jobs.jobs) == 1
    assert isinstance(jobs.jobs[0][0], SendAccountUpdatedEmailJob)


async def test_account_deleted_email_listener() -> None:
    """Queue an account-deletion email for deletions only."""
    jobs = RecordingJobDispatcher()
    listener = SendAccountDeletedEmail(jobs)

    await listener.handle(DELETED)
    await listener.handle(UPDATED)

    assert len(jobs.jobs) == 1
    assert isinstance(jobs.jobs[0][0], SendAccountDeletedEmailJob)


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
