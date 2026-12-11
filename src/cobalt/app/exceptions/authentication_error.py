"""Authentication exception."""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class AuthenticationError(ApplicationError):
    """Raised when a request is not authenticated."""

    status_code: ClassVar[int] = 401
    code: ClassVar[str] = "unauthenticated"
    headers: ClassVar[dict[str, str] | None] = {
        "WWW-Authenticate": "Bearer",
    }

    def __init__(self, message: str = "Unauthenticated.") -> None:
        """Build the authentication error."""
        super().__init__(message)
