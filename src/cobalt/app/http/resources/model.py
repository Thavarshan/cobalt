"""Single model resource."""

from pydantic import BaseModel, ConfigDict


class ModelResource(BaseModel):
    """Serialised representation of an available model."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    provider: str
