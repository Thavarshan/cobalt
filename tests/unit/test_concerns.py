"""Tests for reusable model and service concerns."""

import pytest

from cobalt.app.concerns import (
    AuthorizesRequests,
    DispatchesEvents,
    Notifiable,
)
from cobalt.app.events import UserUpdated
from cobalt.app.exceptions import ForbiddenError
from cobalt.app.models.user import User
from cobalt.app.policies import UserPolicy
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


def build_user(user_id: int, email: str) -> User:
    """Build an unsaved user for policy tests."""
    return User(id=user_id, name="Ada", email=email, password="hash")


def test_user_policy_allows_only_own_record() -> None:
    """Allow viewing, updating and deleting only one's own record."""
    owner = build_user(1, "ada@example.com")
    other = build_user(2, "grace@example.com")
    policy = UserPolicy()

    assert policy.view(owner, owner)
    assert policy.update(owner, owner)
    assert policy.delete(owner, owner)
    assert not policy.view(owner, other)
    assert not policy.update(owner, other)
    assert not policy.delete(owner, other)


def test_authorizes_requests_raises_forbidden() -> None:
    """Raise when the policy denies the action, pass otherwise."""
    owner = build_user(1, "ada@example.com")
    other = build_user(2, "grace@example.com")
    controller = AuthorizesRequests()
    controller.policy = UserPolicy()

    controller.authorize("view", owner, owner)

    with pytest.raises(ForbiddenError):
        controller.authorize("view", owner, other)
