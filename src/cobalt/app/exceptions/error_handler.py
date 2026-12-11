"""Centralized exception handling and error logging.

This module implements the centralized exception handling and error logging.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import structlog
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from cobalt.app.exceptions.application_error import ApplicationError

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Mapping, Sequence

    from fastapi import Request
    from starlette.responses import Response

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class ErrorResponse:
    """Normalized error data used for logging and rendering.

    Attributes:
        status_code: HTTP status code.
        code: Code.
        message: Message text.
        errors: Mapping supplied by the caller.
        headers: HTTP headers mapping.
    """

    status_code: int
    code: str
    message: str
    errors: Mapping[str, Sequence[str]] | None = None
    headers: Mapping[str, str] | None = None

    def payload(self) -> dict[str, Any]:
        """Build the JSON body for this error.

        Returns:
            The JSON body for this error.
        """
        body: dict[str, Any] = {
            "code": self.code,
            "message": self.message,
        }
        if self.errors:
            body["errors"] = {
                field: list(messages) for field, messages in self.errors.items()
            }
        return body


class ErrorHandler:
    """Render every exception as one JSON shape and log it once.

    This class renders every exception as one JSON shape and log it once.
    """

    async def handle(
        self,
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """Normalize, log and render ``exc``.

        Args:
            request: Incoming HTTP request.
            exc: Exception being handled.

        Returns:
            Log and render ``exc``.
        """
        response = self._normalize(exc)
        self._log(request, exc, response)
        return JSONResponse(
            status_code=response.status_code,
            content=response.payload(),
            headers=response.headers,
        )

    def _normalize(self, exc: Exception) -> ErrorResponse:
        """Convert a framework or application exception to an error response."""
        if isinstance(exc, RequestValidationError):
            return self._validation_error(exc)
        if isinstance(exc, HTTPException):
            return self._http_error(exc)
        if isinstance(exc, ApplicationError):
            return self._application_error(exc)
        return ErrorResponse(
            status_code=500,
            code="server_error",
            message="Internal server error.",
        )

    @staticmethod
    def _validation_error(exc: RequestValidationError) -> ErrorResponse:
        """Group validation failures by field."""
        errors: dict[str, list[str]] = {}
        for error in exc.errors():
            location = error.get("loc", ())
            field = ".".join(str(part) for part in location[1:]) or "body"
            message = str(error.get("msg", "Invalid value."))
            errors.setdefault(field, []).append(message)
        return ErrorResponse(
            status_code=422,
            code="validation_error",
            message="The request payload is invalid.",
            errors=errors,
        )

    @staticmethod
    def _http_error(exc: HTTPException) -> ErrorResponse:
        """Use the status and detail supplied by an HTTP exception."""
        return ErrorResponse(
            status_code=exc.status_code,
            code="http_error",
            message=str(exc.detail),
            headers=exc.headers,
        )

    @staticmethod
    def _application_error(exc: ApplicationError) -> ErrorResponse:
        """Use the rendering metadata carried by the application error."""
        return ErrorResponse(
            status_code=exc.status_code,
            code=exc.code,
            message=str(exc),
            errors=exc.errors,
            headers=exc.headers,
        )

    @staticmethod
    def _log(
        request: Request,
        exc: Exception,
        response: ErrorResponse,
    ) -> None:
        """Log the failure with request and error context."""
        context = {
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "code": response.code,
            "error": type(exc).__name__,
        }
        if response.status_code >= 500:
            logger.error("request_failed", **context, exc_info=exc)
        else:
            logger.warning("request_rejected", **context)


default_error_handler = ErrorHandler()


def default_exception_handlers() -> dict[
    int | type[Exception],
    Callable[[Request, Any], Awaitable[Response]],
]:
    """Return the handlers that route every exception through one renderer.

    Returns:
        The handlers that route every exception through one renderer.
    """
    return {
        RequestValidationError: default_error_handler.handle,
        HTTPException: default_error_handler.handle,
        ApplicationError: default_error_handler.handle,
        Exception: default_error_handler.handle,
    }
