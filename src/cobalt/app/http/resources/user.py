"""Single user resource.

This module implements the single user resource.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserResource(BaseModel):
    """Serialised representation of a user.

    Attributes:
        id: Id.
        name: Name of the record.
        email: Email address.
        created_at: Created at.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    created_at: datetime
