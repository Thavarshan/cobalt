"""Store user request payload.

This module implements the store user request payload.
"""

from pydantic import BaseModel, Field

from cobalt.app.rules import EMAIL_PATTERN


class StoreUserRequest(BaseModel):
    """Validated payload for creating a user.

    Attributes:
        name: Name of the record.
        email: Email address.
        password: Password supplied by the caller.
    """

    name: str = Field(min_length=1, max_length=255)
    email: str = Field(
        min_length=3,
        max_length=255,
        pattern=EMAIL_PATTERN,
    )
    password: str = Field(min_length=8, max_length=255)
