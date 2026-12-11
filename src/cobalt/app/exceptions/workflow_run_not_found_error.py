"""Missing workflow run exception."""

from typing import ClassVar

from cobalt.app.exceptions.application_error import ApplicationError


class WorkflowRunNotFoundError(ApplicationError):
    """Raised when a workflow run cannot be found."""

    status_code: ClassVar[int] = 404
    code: ClassVar[str] = "workflow_run_not_found"

    def __init__(self, run_id: str) -> None:
        """Build the error for ``run_id``."""
        super().__init__(f"Workflow run {run_id} not found.")
