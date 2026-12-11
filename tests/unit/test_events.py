"""Tests for domain events and the dispatcher."""

from datetime import UTC, datetime

from cobalt.app.events import (
    Event,
    SyncEventDispatcher,
    UserRegistered,
    UserUpdated,
)
from tests.unit.fakes import RecordingDispatcher


def test_event_exposes_name_and_timestamp() -> None:
    """Expose the concrete event name and an aware timestamp."""
    event = UserRegistered(user_id=1, name="Ada", email="ada@example.com")

    assert event.event_name == "UserRegistered"
    assert event.occurred_at.tzinfo is UTC
    assert isinstance(event.occurred_at, datetime)


async def test_dispatcher_calls_listeners_in_order() -> None:
    """Call every listener for an event, in registration order."""
    calls: list[str] = []

    class First:
        async def handle(self, event: Event) -> None:
            calls.append("first")

    class Second:
        async def handle(self, event: Event) -> None:
            calls.append("second")

    dispatcher = SyncEventDispatcher(
        {UserRegistered: [First(), Second()]},
    )

    await dispatcher.dispatch(
        UserRegistered(user_id=1, name="Ada", email="ada@example.com"),
    )

    assert calls == ["first", "second"]


async def test_dispatcher_ignores_unknown_events() -> None:
    """Do nothing when no listener is registered for an event."""
    dispatcher = SyncEventDispatcher({})

    await dispatcher.dispatch(
        UserUpdated(user_id=1, name="Ada", email="ada@example.com"),
    )


async def test_recording_dispatcher_captures_events() -> None:
    """Record events in the test double."""
    dispatcher = RecordingDispatcher()
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")

    await dispatcher.dispatch(event)

    assert dispatcher.events == [event]
