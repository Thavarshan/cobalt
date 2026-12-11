"""Tests for application exceptions."""

from cobalt.app.exceptions import (
    AuthenticationError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidTokenError,
    UserNotFoundError,
)


def test_user_not_found_error() -> None:
    """Expose the missing identifier in the message."""
    error = UserNotFoundError(7)

    assert error.user_id == 7
    assert str(error) == "User 7 not found."


def test_user_not_found_error_without_identifier() -> None:
    """Use a general message when no identifier is known."""
    error = UserNotFoundError()

    assert error.user_id is None
    assert str(error) == "User not found."


def test_email_already_registered_error() -> None:
    """Expose the duplicate address in the message."""
    error = EmailAlreadyRegisteredError("user@example.com")

    assert error.email == "user@example.com"
    assert "user@example.com" in str(error)


def test_authentication_errors() -> None:
    """Build authentication-related errors with sensible defaults."""
    assert str(AuthenticationError()) == "Unauthenticated."
    assert str(AuthenticationError("Nope.")) == "Nope."
    assert str(InvalidTokenError()) == "Unauthenticated."
    assert str(InvalidCredentialsError()) == (
        "These credentials do not match our records."
    )
