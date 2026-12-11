"""User logged out event.

This module implements the user logged out event.
"""

from dataclasses import dataclass

from cobalt.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserLoggedOut(Event):
    """A user ended an authenticated session.

    Attributes:
        user_id: Identifier of the user.
        email: Email address.
    """

    user_id: int
    email: str
