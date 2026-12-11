"""User updated event."""

from dataclasses import dataclass

from cobalt.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserUpdated(Event):
    """A user account was updated."""

    user_id: int
    name: str
    email: str
