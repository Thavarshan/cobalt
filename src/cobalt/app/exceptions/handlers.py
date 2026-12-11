"""HTTP exception rendering.

Produces JSON error payloads in the same shape Laravel uses, so API
clients see a consistent ``message`` / ``errors`` contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import structlog
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from cobalt.app.exceptions import (
    AuthenticationError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    UserNotFoundError,
)

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from fastapi import Request
    from starlette.responses import Response

logger = structlog.get_logger(__name__)


async def render_validation_error(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Render validation failures as a Laravel-shaped 422 response."""
    errors: dict[str, list[str]] = {}
    for error in exc.errors():
        location = error.get("loc", ())
        field = ".".join(str(part) for part in location[1:]) or "body"
        message = str(error.get("msg", "Invalid value."))
        errors.setdefault(field, []).append(message)
    return JSONResponse(
        status_code=422,
        content={
            "message": "The given data was invalid.",
            "errors": errors,
        },
    )


async def render_http_exception(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    """Render an HTTP exception as JSON."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"message": exc.detail},
        headers=exc.headers,
    )


async def render_user_not_found(
    request: Request,
    exc: UserNotFoundError,
) -> JSONResponse:
    """Render a missing user as a 404 response."""
    return JSONResponse(status_code=404, content={"message": str(exc)})


async def render_email_taken(
    request: Request,
    exc: EmailAlreadyRegisteredError,
) -> JSONResponse:
    """Render a duplicate email as a 422 response."""
    return JSONResponse(
        status_code=422,
        content={"message": str(exc)},
    )


async def render_authentication_error(
    request: Request,
    exc: AuthenticationError,
) -> JSONResponse:
    """Render an authentication failure as a 401 response."""
    return JSONResponse(
        status_code=401,
        content={"message": str(exc)},
        headers={"WWW-Authenticate": "Bearer"},
    )


async def render_invalid_credentials(
    request: Request,
    exc: InvalidCredentialsError,
) -> JSONResponse:
    """Render failed login credentials as a 422 response."""
    message = str(exc)
    return JSONResponse(
        status_code=422,
        content={"message": message, "errors": {"email": [message]}},
    )


async def render_unhandled(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Render unexpected errors as a 500 response."""
    logger.exception("unhandled_exception", path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={"message": "Server Error"},
    )


def default_exception_handlers() -> dict[
    int | type[Exception],
    Callable[[Request, Any], Awaitable[Response]],
]:
    """Return the default exception handler mapping."""
    return {
        RequestValidationError: render_validation_error,
        HTTPException: render_http_exception,
        UserNotFoundError: render_user_not_found,
        EmailAlreadyRegisteredError: render_email_taken,
        AuthenticationError: render_authentication_error,
        InvalidCredentialsError: render_invalid_credentials,
        Exception: render_unhandled,
    }
