"""Run workflow action.

This module implements the run workflow action.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

from cobalt.app.contracts.job_dispatcher import (  # noqa: TC001 - Dishka reads it
    JobDispatcher,
)
from cobalt.app.contracts.workflow_run_repository import (  # noqa: TC001 - Dishka reads it
    WorkflowRunRepository,
)
from cobalt.app.jobs.run_workflow import RunWorkflowJob
from cobalt.app.models.workflow_run import WorkflowRunRecord

if TYPE_CHECKING:
    from uuid import UUID


class RunWorkflowAction:
    """Queue an AI workflow run from values supplied by any delivery layer.

    Attributes:
        jobs: Jobs to dispatch.
        runs: Workflow run repository.
    """

    def __init__(
        self,
        jobs: JobDispatcher,
        runs: WorkflowRunRepository,
    ) -> None:
        """Store the job dispatcher and run repository.

        Args:
            jobs: Jobs to dispatch.
            runs: Workflow run repository.
        """
        self.jobs: JobDispatcher = jobs
        self.runs: WorkflowRunRepository = runs

    async def execute(
        self,
        *,
        prompt: str,
        model: str | None = None,
        user_id: int,
    ) -> UUID:
        """Record and queue the workflow, returning its run identifier.

        Args:
            prompt: Prompt text sent to the model.
            model: Model name.
            user_id: Identifier of the user.

        Returns:
            And queue the workflow, returning its run identifier.
        """
        run_id = uuid4()
        await self.runs.add(
            WorkflowRunRecord(
                id=run_id,
                user_id=user_id,
                status="queued",
                model=model,
                prompt=prompt,
            ),
        )
        await self.jobs.dispatch(
            RunWorkflowJob(
                prompt=prompt,
                model=model,
                run_id=run_id,
                user_id=user_id,
            ),
        )
        return run_id
