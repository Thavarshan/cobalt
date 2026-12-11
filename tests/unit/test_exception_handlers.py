"""Tests for HTTP exception rendering."""

import json
from typing import Any, cast

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from starlette.requests import Request

from cobalt.app.exceptions import (
    AuthenticationError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    UserNotFoundError,
)
from cobalt.app.exceptions.handlers import (
    default_exception_handlers,
    render_authentication_error,
    render_email_taken,
    render_http_exception,
    render_invalid_credentials,
    render_unhandled,
    render_user_not_found,
    render_validation_error,
)


def make_request(path: str = "/") -> Request:
    """Build a minimal Starlette request."""
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": path,
            "headers": [],
            "query_string": b"",
        },
    )


def body(response: Any) -> dict[str, Any]:
    """Decode a JSON response body."""
    return cast("dict[str, Any]", json.loads(response.body))


async def test_render_validation_error() -> None:
    """Group validation errors by field."""
    error = RequestValidationError(
        [
            {
                "loc": ("body", "email"),
                "msg": "Invalid email",
                "type": "value_error",
            },
        ],
    )

    response = await render_validation_error(make_request(), error)

    assert response.status_code == 422
    assert body(response) == {
        "message": "The given data was invalid.",
        "errors": {"email": ["Invalid email"]},
    }


async def test_render_http_exception() -> None:
    """Render an HTTP exception with its status and detail."""
    response = await render_http_exception(
        make_request(),
        HTTPException(status_code=403, detail="Forbidden"),
    )

    assert response.status_code == 403
    assert body(response) == {"message": "Forbidden"}


async def test_render_user_not_found() -> None:
    """Render a missing user as a 404 response."""
    response = await render_user_not_found(
        make_request(),
        UserNotFoundError(3),
    )

    assert response.status_code == 404
    assert body(response) == {"message": "User 3 not found."}


async def test_render_email_taken() -> None:
    """Render a duplicate email as a 422 response."""
    response = await render_email_taken(
        make_request(),
        EmailAlreadyRegisteredError("ada@example.com"),
    )

    assert response.status_code == 422


async def test_render_authentication_error() -> None:
    """Render an authentication failure with a challenge header."""
    response = await render_authentication_error(
        make_request(),
        AuthenticationError(),
    )

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert body(response) == {"message": "Unauthenticated."}


async def test_render_invalid_credentials() -> None:
    """Render failed credentials as a Laravel-shaped 422 response."""
    response = await render_invalid_credentials(
        make_request(),
        InvalidCredentialsError(),
    )

    assert response.status_code == 422
    payload = body(response)
    assert payload["message"] == ("These credentials do not match our records.")
    assert "email" in payload["errors"]


async def test_render_unhandled() -> None:
    """Render unexpected errors as a 500 response."""
    response = await render_unhandled(make_request(), RuntimeError("boom"))

    assert response.status_code == 500
    assert body(response) == {"message": "Server Error"}


def test_default_exception_handlers_cover_domain_errors() -> None:
    """Register a handler for every domain exception."""
    handlers = default_exception_handlers()

    assert handlers[RequestValidationError] is render_validation_error
    assert handlers[HTTPException] is render_http_exception
    assert handlers[UserNotFoundError] is render_user_not_found
    assert handlers[EmailAlreadyRegisteredError] is render_email_taken
    assert handlers[AuthenticationError] is render_authentication_error
    assert handlers[InvalidCredentialsError] is render_invalid_credentials
