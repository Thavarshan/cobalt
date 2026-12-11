"""Authentication middleware."""

from __future__ import annotations

from typing import TYPE_CHECKING

from starlette.middleware.base import BaseHTTPMiddleware

from cobalt.app.auth.guards import resolve_user, token_from_request
from cobalt.app.exceptions import AuthenticationError
from cobalt.app.exceptions.error_handler import default_error_handler

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from starlette.requests import Request
    from starlette.responses import Response


class AuthenticateMiddleware(BaseHTTPMiddleware):
    """Require a valid bearer token on protected routes."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Authenticate the request unless its path is public."""
        if (
            request.method == "OPTIONS"
            or self._is_public(request)
            or not self._is_protected(request)
        ):
            return await call_next(request)

        try:
            await resolve_user(request, token_from_request(request))
        except AuthenticationError as exc:
            return await default_error_handler.handle(request, exc)
        return await call_next(request)

    @staticmethod
    def _is_public(request: Request) -> bool:
        """Return whether the request path is configured as public."""
        public_paths = request.app.state.config.get(
            "http.auth.public_paths",
            [],
        )
        return any(
            request.url.path == path
            or request.url.path.startswith(path.rstrip("/") + "/")
            for path in public_paths
        )

    @staticmethod
    def _is_protected(request: Request) -> bool:
        """Return whether the request path is configured as protected."""
        protected_paths = request.app.state.config.get(
            "http.auth.protected_paths",
            [],
        )
        return any(
            request.url.path == path
            or request.url.path.startswith(path.rstrip("/") + "/")
            for path in protected_paths
        )
