"""Run workflow action."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.job_dispatcher import (  # noqa: TC001 - Dishka reads it
    JobDispatcher,
)
from cobalt.app.jobs.run_workflow import RunWorkflowJob

if TYPE_CHECKING:
    from uuid import UUID


class RunWorkflowAction:
    """Queue an AI workflow run from values supplied by any delivery layer."""

    def __init__(self, jobs: JobDispatcher) -> None:
        """Store the job dispatcher."""
        self.jobs: JobDispatcher = jobs

    async def execute(
        self,
        *,
        prompt: str,
        model: str | None = None,
    ) -> UUID:
        """Queue the workflow and return its job identifier."""
        return await self.jobs.dispatch(
            RunWorkflowJob(prompt=prompt, model=model),
        )
