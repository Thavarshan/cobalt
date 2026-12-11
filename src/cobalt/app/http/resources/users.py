"""User collection resource.

This module implements the user collection resource.
"""

from pydantic import BaseModel

from cobalt.app.http.resources.user import UserResource


class UsersResource(BaseModel):
    """Serialised collection of users.

    Attributes:
        data: Raw configuration data.
    """

    data: list[UserResource]
