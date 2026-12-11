"""Tests for event broadcasting."""

from structlog.testing import capture_logs

from cobalt.app.broadcasting import LogBroadcaster
from cobalt.app.events import UserRegistered


async def test_log_broadcaster_writes_a_log_entry() -> None:
    """Log the broadcast instead of publishing it externally."""
    event = UserRegistered(user_id=1, name="Ada", email="ada@example.com")

    with capture_logs() as logs:
        await LogBroadcaster().broadcast("users", event)

    assert logs[0]["event"] == "event_broadcast"
    assert logs[0]["channel"] == "users"
    assert logs[0]["event_name"] == "UserRegistered"
