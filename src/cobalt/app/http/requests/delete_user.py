"""Delete user request payload."""

from pydantic import BaseModel, Field


class DeleteUserRequest(BaseModel):
    """Identifier of the user to delete."""

    id: int = Field(gt=0)
