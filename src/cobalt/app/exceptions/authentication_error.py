"""Authentication exception.

This module implements the authentication exception.
"""

from collections.abc import Mapping
from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class AuthenticationError(ApplicationError):
    """Raised when a request is not authenticated.

    Attributes:
        message: Message text.
    """

    status_code: ClassVar[int] = 401
    code: ClassVar[str] = "unauthenticated"
    headers: ClassVar[Mapping[str, str] | None] = {
        "WWW-Authenticate": "Bearer",
    }

    def __init__(self, message: str = "Unauthenticated.") -> None:
        """Build the authentication error.

        Args:
            message: Message text.
        """
        super().__init__(message)
