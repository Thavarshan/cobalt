"""User deleted event."""

from dataclasses import dataclass

from cobalt.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserDeleted(Event):
    """A user account was deleted."""

    user_id: int
    name: str
    email: str
