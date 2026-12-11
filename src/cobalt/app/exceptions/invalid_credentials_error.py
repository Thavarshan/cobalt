"""Invalid credentials exception.

This module implements the invalid credentials exception.
"""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class InvalidCredentialsError(ApplicationError):
    """Raised when login credentials do not match a user.

    Attributes:
        status_code: HTTP status code.
        code: Class var supplied by the caller.
    """

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_credentials"

    def __init__(self) -> None:
        """Build the invalid-credentials error.

        The invalid-credentials error is built.
        """
        super().__init__("These credentials do not match our records.")
        self.errors = {"email": [str(self)]}
