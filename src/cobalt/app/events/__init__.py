"""Domain events.

This module implements the domain events.
"""

from cobalt.app.events.dispatcher import SyncEventDispatcher
from cobalt.app.events.event import Event
from cobalt.app.events.user_authenticated import UserAuthenticated
from cobalt.app.events.user_deleted import UserDeleted
from cobalt.app.events.user_logged_out import UserLoggedOut
from cobalt.app.events.user_registered import UserRegistered
from cobalt.app.events.user_updated import UserUpdated

__all__ = [
    "Event",
    "SyncEventDispatcher",
    "UserAuthenticated",
    "UserDeleted",
    "UserLoggedOut",
    "UserRegistered",
    "UserUpdated",
]
