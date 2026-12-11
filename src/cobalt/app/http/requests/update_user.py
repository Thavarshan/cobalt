"""Update user request payload."""

from pydantic import BaseModel, Field

from cobalt.app.http.requests.store_user import EMAIL_PATTERN


class UpdateUserRequest(BaseModel):
    """Validated payload for updating a user."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: str | None = Field(
        default=None,
        min_length=3,
        max_length=255,
        pattern=EMAIL_PATTERN,
    )
    password: str | None = Field(default=None, min_length=8, max_length=255)
