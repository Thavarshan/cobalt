"""Tests for reusable model and service concerns."""

import pytest

from cobalt.app.concerns import DispatchesEvents, Notifiable
from cobalt.app.events import UserUpdated
from cobalt.app.models.user import User
from tests.unit.fakes import RecordingDispatcher


def test_user_has_timestamps() -> None:
    """Give the user model creation and update timestamps."""
    assert "created_at" in User.__table__.columns
    assert "updated_at" in User.__table__.columns


def test_notifiable_base_requires_an_address() -> None:
    """Require models to provide their notification address."""
    with pytest.raises(NotImplementedError):
        _ = Notifiable().notification_email


def test_user_exposes_notification_email() -> None:
    """Return the email address used for notifications."""
    user = User(name="Ada", email="ada@example.com", password="hash")

    assert user.notification_email == "ada@example.com"


async def test_dispatches_events_concern(
    dispatcher: RecordingDispatcher,
) -> None:
    """Forward events to the configured dispatcher."""

    class Service(DispatchesEvents):
        def __init__(self, events: RecordingDispatcher) -> None:
            self.events = events

    service = Service(dispatcher)
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")

    await service.dispatch(event)

    assert dispatcher.events == [event]
