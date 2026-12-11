"""Duplicate email exception."""

from cobalt.app.exceptions.application_error import ApplicationError


class EmailAlreadyRegisteredError(ApplicationError):
    """Raised when an email address is already in use."""

    def __init__(self, email: str) -> None:
        """Build the error for ``email``."""
        self.email = email
        super().__init__(f"The email {email} is already registered.")
