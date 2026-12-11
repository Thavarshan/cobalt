"""Single user resource."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserResource(BaseModel):
    """Serialised representation of a user."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    created_at: datetime
