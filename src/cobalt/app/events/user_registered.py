"""User registered event.

This module implements the user registered event.
"""

from dataclasses import dataclass

from cobalt.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserRegistered(Event):
    """A new user account was created.

    Attributes:
        user_id: Identifier of the user.
        name: Name of the record.
        email: Email address.
    """

    user_id: int
    name: str
    email: str
