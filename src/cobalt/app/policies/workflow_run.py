"""Workflow run authorization policy.

This module implements the workflow run authorization policy.
"""

from cobalt.app.models.user import User
from cobalt.app.models.workflow_run import WorkflowRunRecord


class WorkflowRunPolicy:
    """Determine which workflow runs an authenticated user may access.

    This class determines which workflow runs an authenticated user may access.
    """

    def view(self, user: User, record: WorkflowRunRecord) -> bool:
        """Allow viewing only one's own workflow runs.

        Args:
            user: User record.
            record: Record to persist or inspect.

        Returns:
            Whether the condition holds.
        """
        return user.id == record.user_id
