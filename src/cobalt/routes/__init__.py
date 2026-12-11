"""Route registration.

Contains the ``Route`` facade used by the route files, plus the ``/v1``
router that mounts the versioned route definitions. Per-route middleware is
attached with the Laravel-style ``.middleware(...)`` chain, for example
``routes.get("/me", (AuthController, "me")).middleware(authenticate)``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fastapi import APIRouter
from fastapi.params import Depends

if TYPE_CHECKING:
    from collections.abc import Callable

    from fastapi.routing import APIRoute

    ControllerAction = tuple[type[Any], str]


class RouteRegistration:
    """A registered route that accepts per-route middleware.

    Attributes:
        _router: API router registration.
        _path: Path to resolve.
        _endpoint: Callable supplied by the caller.
        _method: HTTP method.
        _options: Additional options passed through to the framework.
    """

    def __init__(
        self,
        router: APIRouter,
        path: str,
        endpoint: Callable[..., Any],
        method: str,
        options: dict[str, Any],
    ) -> None:
        """Store the route definition and register it on ``router``.

        Args:
            router: API router registration.
            path: Path to resolve.
            endpoint: Callable supplied by the caller.
            method: HTTP method.
            options: Additional options passed through to the framework.
        """
        self._router = router
        self._path = path
        self._endpoint = endpoint
        self._method = method
        self._options = options
        self._dependencies: list[Any] = list(options.pop("dependencies", ()))
        self._route: APIRoute | None = None
        self._register()

    def middleware(self, *middleware: Any) -> RouteRegistration:
        """Attach per-route middleware dependencies to this route.

        Args:
            middleware: Middleware classes to register.

        Returns:
            Per-route middleware dependencies to this route.
        """
        self._dependencies.extend(middleware)
        self._register()
        return self

    def _register(self) -> None:
        """(Re)register the route with the current dependencies."""
        if self._route is not None:
            self._router.routes.remove(self._route)
        self._router.add_api_route(
            self._path,
            self._endpoint,
            methods=[self._method],
            dependencies=[
                dependency
                if isinstance(dependency, Depends)
                else Depends(dependency)
                for dependency in self._dependencies
            ],
            **self._options,
        )
        self._route = self._router.routes[-1]  # type: ignore[assignment]


class Route:
    """Register controller actions on an ``APIRouter``.

    Attributes:
        _router: API router registration.
    """

    def __init__(self, router: APIRouter) -> None:
        """Store the router that routes are registered on.

        Args:
            router: API router registration.
        """
        self._router = router

    def get(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``GET`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``GET`` route for a controller action.
        """
        return self._add("GET", path, action, **options)

    def post(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``POST`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``POST`` route for a controller action.
        """
        return self._add("POST", path, action, **options)

    def put(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``PUT`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``PUT`` route for a controller action.
        """
        return self._add("PUT", path, action, **options)

    def patch(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``PATCH`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``PATCH`` route for a controller action.
        """
        return self._add("PATCH", path, action, **options)

    def delete(
        self,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Register a ``DELETE`` route for a controller action.

        Args:
            path: Path to resolve.
            action: Action to perform.
            options: Additional options passed through to the framework.

        Returns:
            A ``DELETE`` route for a controller action.
        """
        return self._add("DELETE", path, action, **options)

    def _add(
        self,
        method: str,
        path: str,
        action: ControllerAction,
        **options: Any,
    ) -> RouteRegistration:
        """Bind ``action`` to ``path`` and register it on the router."""
        controller, action_name = action
        return RouteRegistration(
            self._router,
            path,
            getattr(controller(), action_name),
            method,
            options,
        )


def api_router() -> APIRouter:
    """Build the versioned API router under ``/v1``.

    Returns:
        The versioned API router under ``/v1``.
    """
    from cobalt.routes.api.v1 import router as v1_router

    router = APIRouter()
    router.include_router(v1_router, prefix="/v1")
    return router


__all__ = ["Route", "RouteRegistration", "api_router"]
