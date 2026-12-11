"""Duplicate email exception."""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class EmailAlreadyRegisteredError(ApplicationError):
    """Raised when an email address is already in use."""

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "email_already_registered"

    def __init__(self, email: str) -> None:
        """Build the error for ``email``."""
        self.email = email
        super().__init__(f"The email {email} is already registered.")
