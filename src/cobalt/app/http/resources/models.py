"""Model collection resource.

This module implements the model collection resource.
"""

from pydantic import BaseModel

from cobalt.app.http.resources.model import ModelResource


class ModelsResource(BaseModel):
    """Serialised model catalog.

    Attributes:
        default: Value used when no value is supplied.
        data: Raw configuration data.
    """

    default: str | None = None
    data: list[ModelResource]
