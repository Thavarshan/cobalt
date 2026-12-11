"""Authentication exception."""

from cobalt.app.exceptions.application_error import ApplicationError


class AuthenticationError(ApplicationError):
    """Raised when a request is not authenticated."""

    def __init__(self, message: str = "Unauthenticated.") -> None:
        """Build the authentication error."""
        super().__init__(message)
