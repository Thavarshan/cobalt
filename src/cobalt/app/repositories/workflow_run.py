"""SQLAlchemy workflow run repository."""

from uuid import UUID

from cobalt.app.models.workflow_run import WorkflowRunRecord
from cobalt.app.repositories.repository import Repository


class SqlWorkflowRunRepository(Repository[WorkflowRunRecord]):
    """SQLAlchemy persistence operations for workflow runs."""

    model = WorkflowRunRecord

    async def find(self, run_id: UUID) -> WorkflowRunRecord | None:  # type: ignore[override]
        """Return the run with ``run_id`` or ``None``."""
        return await self.session.get(self.model, run_id)
