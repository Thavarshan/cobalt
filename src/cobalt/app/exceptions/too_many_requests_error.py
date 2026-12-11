"""Too many attempts exception.

This module implements the too many attempts exception.
"""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class TooManyRequestsError(ApplicationError):
    """Raised when a client exceeds the configured request limit.

    Attributes:
        message: Message text.
    """

    status_code: ClassVar[int] = 429
    code: ClassVar[str] = "too_many_requests"

    def __init__(
        self,
        message: str = "Too many attempts. Please try again later.",
    ) -> None:
        """Build the too-many-requests error.

        Args:
            message: Message text.
        """
        super().__init__(message)
