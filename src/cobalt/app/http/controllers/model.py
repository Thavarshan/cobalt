"""Model controller.

This module implements the model controller.
"""

from dishka import FromDishka

from cobalt.app.http.controllers.controller import Controller
from cobalt.app.http.resources.model import ModelResource
from cobalt.app.http.resources.models import ModelsResource
from cobalt.app.services.model_catalog import ModelCatalog


class ModelController(Controller):
    """Expose the configured model catalog.

    The configured model catalog is exposed.
    """

    async def index(
        self,
        catalog: FromDishka[ModelCatalog],
    ) -> ModelsResource:
        """List every model available to workflows.

        Args:
            catalog: Model catalog.

        Returns:
            Every model available to workflows.
        """
        return ModelsResource(
            default=catalog.default,
            data=[
                ModelResource.model_validate(model) for model in catalog.all()
            ],
        )
