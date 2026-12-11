"""Tests for centralized exception handling."""

import json
from typing import Any, cast

import pytest
import structlog
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.requests import Request

from cobalt.app.exceptions import (
    ApplicationError,
    AuthenticationError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidTokenError,
    UserNotFoundError,
)
from cobalt.app.exceptions.error_handler import (
    ErrorHandler,
    default_error_handler,
    default_exception_handlers,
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


async def test_validation_error_groups_fields() -> None:
    """Group validation errors by field and use the error envelope."""
    error = RequestValidationError(
        [
            {
                "loc": ("body", "email"),
                "msg": "Invalid email",
                "type": "value_error",
            },
        ],
    )

    response = await ErrorHandler().handle(make_request(), error)

    assert response.status_code == 422
    assert body(response) == {
        "code": "validation_error",
        "message": "The request payload is invalid.",
        "errors": {"email": ["Invalid email"]},
    }


async def test_validation_error_falls_back_to_body() -> None:
    """Fall back to a body field and default message when missing."""
    error = RequestValidationError([{"loc": ("body",)}])

    response = await ErrorHandler().handle(make_request(), error)

    assert body(response)["errors"] == {"body": ["Invalid value."]}


async def test_http_exception_uses_status_and_detail() -> None:
    """Render an HTTP exception with its status and detail."""
    response = await ErrorHandler().handle(
        make_request(),
        HTTPException(status_code=403, detail="Forbidden"),
    )

    assert response.status_code == 403
    assert body(response) == {
        "code": "http_error",
        "message": "Forbidden",
    }


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (ApplicationError(), 500, "application_error"),
        (UserNotFoundError(3), 404, "user_not_found"),
        (
            EmailAlreadyRegisteredError("ada@example.com"),
            422,
            "email_already_registered",
        ),
        (AuthenticationError(), 401, "unauthenticated"),
        (InvalidTokenError(), 401, "unauthenticated"),
        (InvalidCredentialsError(), 422, "invalid_credentials"),
    ],
)
async def test_application_errors_carry_rendering_metadata(
    error: ApplicationError,
    status: int,
    code: str,
) -> None:
    """Render application errors from metadata on the exception class."""
    response = await ErrorHandler().handle(make_request(), error)

    assert response.status_code == status
    assert body(response)["code"] == code
    assert body(response)["message"] == str(error)


async def test_authentication_error_adds_challenge_header() -> None:
    """Add the bearer challenge to authentication failures."""
    response = await ErrorHandler().handle(
        make_request(),
        AuthenticationError(),
    )

    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_invalid_credentials_include_field_errors() -> None:
    """Expose invalid credentials as an email field error."""
    response = await ErrorHandler().handle(
        make_request(),
        InvalidCredentialsError(),
    )

    payload = body(response)
    assert payload["errors"] == {
        "email": ["These credentials do not match our records."],
    }


async def test_unhandled_error_is_hidden_and_logged() -> None:
    """Hide internal details and log unexpected failures."""
    error = RuntimeError("database password leaked")

    with structlog.testing.capture_logs() as logs:
        response = await ErrorHandler().handle(
            make_request("/boom"),
            error,
        )

    assert response.status_code == 500
    assert body(response) == {
        "code": "server_error",
        "message": "Internal server error.",
    }
    assert logs[0]["event"] == "request_failed"
    assert logs[0]["log_level"] == "error"
    assert logs[0]["method"] == "GET"
    assert logs[0]["path"] == "/boom"
    assert logs[0]["status"] == 500
    assert logs[0]["code"] == "server_error"
    assert logs[0]["error"] == "RuntimeError"
    assert logs[0]["exc_info"] is error


async def test_client_error_is_logged_as_warning() -> None:
    """Log expected client failures at warning level."""
    with structlog.testing.capture_logs() as logs:
        await ErrorHandler().handle(
            make_request("/missing"),
            UserNotFoundError(9),
        )

    assert logs[0]["event"] == "request_rejected"
    assert logs[0]["log_level"] == "warning"
    assert logs[0]["status"] == 404
    assert logs[0]["code"] == "user_not_found"


def test_default_handlers_use_the_central_error_handler() -> None:
    """Route every registered exception through the same renderer."""
    handlers = default_exception_handlers()

    assert set(handlers) == {
        RequestValidationError,
        HTTPException,
        ApplicationError,
        Exception,
    }
    assert all(
        handler == default_error_handler.handle for handler in handlers.values()
    )
