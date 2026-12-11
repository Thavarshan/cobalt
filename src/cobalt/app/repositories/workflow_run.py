"""SQLAlchemy workflow run repository.

This module implements the sQLAlchemy workflow run repository.
"""

from uuid import UUID

from cobalt.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from cobalt.app.models.workflow_run import WorkflowRunRecord
from cobalt.app.repositories.repository import Repository


class SqlWorkflowRunRepository(
    Repository[WorkflowRunRecord],
    WorkflowRunRepository,
):
    """SQLAlchemy persistence operations for workflow runs.

    This class provides sQLAlchemy persistence operations for workflow runs.
    """

    model = WorkflowRunRecord

    async def find(self, identifier: int | UUID) -> WorkflowRunRecord | None:
        """Return the run with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.

        Returns:
            The run with ``identifier`` or ``None``.
        """
        return await self.session.get(self.model, identifier)
