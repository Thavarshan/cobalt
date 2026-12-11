"""Workflow run authorization policy."""

from cobalt.app.models.user import User
from cobalt.app.models.workflow_run import WorkflowRunRecord


class WorkflowRunPolicy:
    """Determine which workflow runs an authenticated user may access."""

    def view(self, user: User, record: WorkflowRunRecord) -> bool:
        """Allow viewing only one's own workflow runs."""
        return user.id == record.user_id
