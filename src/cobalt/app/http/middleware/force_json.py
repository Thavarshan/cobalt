"""JSON request middleware.

This module implements the jSON request middleware.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from cobalt.app.exceptions.error_handler import default_error_handler
from cobalt.app.support.path import matches_path

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from starlette.requests import Request
    from starlette.responses import Response

JSON_MEDIA_TYPE = "application/json"


def is_json_content_type(value: str) -> bool:
    """Return whether ``value`` is a JSON media type.

    Args:
        value: Value to process.

    Returns:
        Whether ``value`` is a JSON media type.
    """
    media_type = value.partition(";")[0].strip().lower()
    return media_type == JSON_MEDIA_TYPE or media_type.endswith("+json")


def accepts_json(value: str | None) -> bool:
    """Return whether an ``Accept`` header allows a JSON response.

    Args:
        value: Value to process.

    Returns:
        Whether an ``Accept`` header allows a JSON response.
    """
    if not value:
        return True
    for item in value.split(","):
        media_type = item.partition(";")[0].strip().lower()
        if media_type in {"*/*", "application/*", JSON_MEDIA_TYPE}:
            return True
        if media_type.endswith("+json"):
            return True
    return False


class ForceJsonMiddleware(BaseHTTPMiddleware):
    """Reject browser page requests and non-JSON request bodies.

    This class rejects browser page requests and non-JSON request bodies.
    """

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Enforce JSON request and response media types.

        Args:
            request: Incoming HTTP request.
            call_next: Next middleware in the chain.

        Returns:
            JSON request and response media types.
        """
        if request.method == "OPTIONS" or self._is_ignored(request):
            return await call_next(request)

        if not accepts_json(request.headers.get("accept")):
            return await default_error_handler.handle(
                request,
                HTTPException(
                    status_code=406,
                    detail=(
                        "Not Acceptable. Only application/json responses "
                        "are supported."
                    ),
                ),
            )

        if self._has_body(request) and not is_json_content_type(
            request.headers.get("content-type", ""),
        ):
            return await default_error_handler.handle(
                request,
                HTTPException(
                    status_code=415,
                    detail=(
                        "Unsupported Media Type. Content-Type must be "
                        "application/json."
                    ),
                ),
            )

        return await call_next(request)

    @staticmethod
    def _has_body(request: Request) -> bool:
        """Return whether the request declares a body."""
        length = request.headers.get("content-length")
        return bool(length and length != "0") or bool(
            request.headers.get("transfer-encoding"),
        )

    @staticmethod
    def _is_ignored(request: Request) -> bool:
        """Return whether the path is exempt from JSON enforcement."""
        return matches_path(
            request.url.path,
            request.app.state.config.get("http.json.ignore_paths", []),
        )
