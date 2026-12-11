"""Forbidden exception.

This module implements the forbidden exception.
"""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class ForbiddenError(ApplicationError):
    """Raised when an authenticated user may not perform an action.

    Attributes:
        message: Message text.
    """

    status_code: ClassVar[int] = 403
    code: ClassVar[str] = "forbidden"

    def __init__(self, message: str = "This action is unauthorized.") -> None:
        """Build the forbidden error.

        Args:
            message: Message text.
        """
        super().__init__(message)
