"""Invalid model exception."""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class InvalidModelError(ApplicationError):
    """Raised when a model identifier is not in the configured catalog."""

    status_code: ClassVar[int] = 422
    code: ClassVar[str] = "invalid_model"

    def __init__(self, model: str) -> None:
        """Build an error for ``model``."""
        super().__init__(f"The model [{model}] is not available.")
