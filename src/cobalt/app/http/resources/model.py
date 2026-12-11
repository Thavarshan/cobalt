"""Single model resource.

This module implements the single model resource.
"""

from pydantic import BaseModel, ConfigDict


class ModelResource(BaseModel):
    """Serialised representation of an available model.

    Attributes:
        id: Id.
        name: Name of the record.
        provider: Service provider instance.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    provider: str
