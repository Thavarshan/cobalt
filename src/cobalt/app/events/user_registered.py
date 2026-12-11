"""User registered event."""

from dataclasses import dataclass

from cobalt.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserRegistered(Event):
    """A new user account was created."""

    user_id: int
    name: str
    email: str
