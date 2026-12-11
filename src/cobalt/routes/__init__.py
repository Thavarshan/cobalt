"""Route registration.

Contains the Laravel-style ``Route`` facade used by the route files, plus
the ``/api`` router that mounts the versioned route definitions.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, Depends

from cobalt.app.auth.guards import authenticate

if TYPE_CHECKING:
    ControllerAction = tuple[type[Any], str]


class Route:
    """Register controller actions on an ``APIRouter``."""

    def __init__(self, router: APIRouter) -> None:
        """Store the router that routes are registered on."""
        self._router = router

    def get(
        self,
        path: str,
        action: ControllerAction,
        *,
        auth: bool = False,
        **options: Any,
    ) -> None:
        """Register a ``GET`` route for a controller action."""
        self._add("GET", path, action, auth=auth, **options)

    def post(
        self,
        path: str,
        action: ControllerAction,
        *,
        auth: bool = False,
        **options: Any,
    ) -> None:
        """Register a ``POST`` route for a controller action."""
        self._add("POST", path, action, auth=auth, **options)

    def put(
        self,
        path: str,
        action: ControllerAction,
        *,
        auth: bool = False,
        **options: Any,
    ) -> None:
        """Register a ``PUT`` route for a controller action."""
        self._add("PUT", path, action, auth=auth, **options)

    def patch(
        self,
        path: str,
        action: ControllerAction,
        *,
        auth: bool = False,
        **options: Any,
    ) -> None:
        """Register a ``PATCH`` route for a controller action."""
        self._add("PATCH", path, action, auth=auth, **options)

    def delete(
        self,
        path: str,
        action: ControllerAction,
        *,
        auth: bool = False,
        **options: Any,
    ) -> None:
        """Register a ``DELETE`` route for a controller action."""
        self._add("DELETE", path, action, auth=auth, **options)

    def _add(
        self,
        method: str,
        path: str,
        action: ControllerAction,
        *,
        auth: bool,
        **options: Any,
    ) -> None:
        """Bind ``action`` to ``path`` and add it to the router."""
        controller, action_name = action
        endpoint = getattr(controller(), action_name)
        dependencies = list(options.pop("dependencies", ()))
        if auth:
            dependencies.append(Depends(authenticate))
        if dependencies:
            options["dependencies"] = dependencies
        self._router.add_api_route(
            path,
            endpoint,
            methods=[method],
            **options,
        )


def api_router() -> APIRouter:
    """Build the ``/api`` router with the v1 routes attached."""
    from cobalt.routes.api.v1 import router as v1_router

    router = APIRouter(prefix="/api")
    router.include_router(v1_router, prefix="/v1")
    return router


__all__ = ["Route", "api_router"]
