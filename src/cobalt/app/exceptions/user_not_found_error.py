"""Missing user exception."""

from cobalt.app.exceptions.application_error import ApplicationError


class UserNotFoundError(ApplicationError):
    """Raised when a user cannot be found."""

    def __init__(self, user_id: int) -> None:
        """Build the error for ``user_id``."""
        self.user_id = user_id
        super().__init__(f"User {user_id} not found.")
