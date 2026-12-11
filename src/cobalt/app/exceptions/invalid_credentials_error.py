"""Invalid credentials exception."""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class InvalidCredentialsError(ApplicationError):
    """Raised when login credentials do not match a user."""

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_credentials"

    def __init__(self) -> None:
        """Build the invalid-credentials error."""
        super().__init__("These credentials do not match our records.")
        self.errors = {"email": [str(self)]}
