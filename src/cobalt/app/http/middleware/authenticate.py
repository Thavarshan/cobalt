"""Authentication middleware."""

from __future__ import annotations

from typing import TYPE_CHECKING

from starlette.middleware.base import BaseHTTPMiddleware

from cobalt.app.auth.guards import resolve_user
from cobalt.app.contracts.authenticator import Authenticator
from cobalt.app.exceptions import AuthenticationError
from cobalt.app.exceptions.error_handler import default_error_handler
from cobalt.app.support.path import matches_path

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
            auth: Authenticator = await request.state.dishka_container.get(
                Authenticator,
            )
            await resolve_user(request, auth)
        except AuthenticationError as exc:
            return await default_error_handler.handle(request, exc)
        return await call_next(request)

    @staticmethod
    def _is_public(request: Request) -> bool:
        """Return whether the request path is configured as public."""
        return matches_path(
            request.url.path,
            request.app.state.config.get("http.auth.public_paths", []),
        )

    @staticmethod
    def _is_protected(request: Request) -> bool:
        """Return whether the request path is configured as protected."""
        return matches_path(
            request.url.path,
            request.app.state.config.get("http.auth.protected_paths", []),
        )
