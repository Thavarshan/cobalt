"""Missing user exception.

This module implements the missing user exception.
"""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class UserNotFoundError(ApplicationError):
    """Raised when a user cannot be found.

    Attributes:
        user_id: Identifier of the user.
    """

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "user_not_found"

    def __init__(self, user_id: int | None = None) -> None:
        """Build the error for ``user_id``, when one is known.

        Args:
            user_id: Identifier of the user.
        """
        self.user_id = user_id
        message = (
            f"User {user_id} not found."
            if user_id is not None
            else "User not found."
        )
        super().__init__(message)
