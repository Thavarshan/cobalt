"""User deleted event.

This module implements the user deleted event.
"""

from dataclasses import dataclass

from cobalt.app.events.event import Event


@dataclass(frozen=True, kw_only=True)
class UserDeleted(Event):
    """A user account was deleted.

    Attributes:
        user_id: Identifier of the user.
        name: Name of the record.
        email: Email address.
    """

    user_id: int
    name: str
    email: str
