"""Invalid queued job error."""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class InvalidJobError(ApplicationError):
    """Raised when a stored job cannot be resolved or executed."""

    status_code: ClassVar[int] = 500
    code: ClassVar[str] = "invalid_job"

    def __init__(self, path: str) -> None:
        """Build an error for ``path``."""
        super().__init__(f"The job [{path}] could not be resolved.")
