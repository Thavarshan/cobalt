"""User authenticated event."""

from dataclasses import dataclass

from cobalt.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserAuthenticated(Event):
    """A user authenticated successfully."""

    user_id: int
    email: str
