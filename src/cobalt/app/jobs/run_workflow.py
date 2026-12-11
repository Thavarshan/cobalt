"""Run workflow job.

This module implements the run workflow job.
"""

from uuid import UUID

import structlog

from cobalt.app.contracts.workflow_runner import WorkflowRunner
from cobalt.app.jobs.job import Job

logger = structlog.get_logger(__name__)


class RunWorkflowJob(Job):
    """Run an AI workflow for a prompt in the background.

    Attributes:
        prompt: Prompt text sent to the model.
        model: Model name.
        run_id: Identifier of the workflow run.
        user_id: Identifier of the user.
    """

    queue = "ai"
    tries = 2
    backoff = (10.0, 60.0)
    timeout = 120.0

    prompt: str
    model: str | None = None
    run_id: UUID
    user_id: int

    async def handle(  # type: ignore[override]
        self,
        workflows: WorkflowRunner,
    ) -> None:
        """Run the workflow and log the response size.

        Args:
            workflows: Workflow runner supplied by the caller.
        """
        response = await workflows.run(
            prompt=self.prompt,
            model=self.model,
            run_id=self.run_id,
        )
        logger.info(
            "workflow_completed",
            model=self.model,
            response_chars=len(response),
        )
