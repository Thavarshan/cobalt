"""Store user request payload."""

from pydantic import BaseModel, Field

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class StoreUserRequest(BaseModel):
    """Validated payload for creating a user."""

    name: str = Field(min_length=1, max_length=255)
    email: str = Field(
        min_length=3,
        max_length=255,
        pattern=EMAIL_PATTERN,
    )
    password: str = Field(min_length=8, max_length=255)
