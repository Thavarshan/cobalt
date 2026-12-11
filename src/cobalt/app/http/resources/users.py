"""User collection resource."""

from pydantic import BaseModel

from cobalt.app.http.resources.user import UserResource


class UsersResource(BaseModel):
    """Serialised collection of users."""

    data: list[UserResource]
