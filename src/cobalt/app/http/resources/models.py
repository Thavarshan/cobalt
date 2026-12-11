"""Model collection resource."""

from pydantic import BaseModel

from cobalt.app.http.resources.model import ModelResource


class ModelsResource(BaseModel):
    """Serialised model catalog."""

    default: str | None = None
    data: list[ModelResource]
