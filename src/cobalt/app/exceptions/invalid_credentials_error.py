"""Invalid credentials exception."""

from cobalt.app.exceptions.application_error import ApplicationError


class InvalidCredentialsError(ApplicationError):
    """Raised when login credentials do not match a user."""

    def __init__(self) -> None:
        """Build the invalid-credentials error."""
        super().__init__("These credentials do not match our records.")
