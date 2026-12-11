"""User logged out event."""

from dataclasses import dataclass

from cobalt.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserLoggedOut(Event):
    """A user ended an authenticated session."""

    user_id: int
    email: str
