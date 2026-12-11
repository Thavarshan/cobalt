"""Workflow controller."""

from dishka import FromDishka

from cobalt.app.actions.run_workflow import RunWorkflowAction
from cobalt.app.http.controllers.controller import Controller
from cobalt.app.http.requests.run_workflow import RunWorkflowRequest
from cobalt.app.http.resources.workflow_run import WorkflowRunResource


class WorkflowController(Controller):
    """Handle AI workflow run requests."""

    async def store(
        self,
        request: RunWorkflowRequest,
        action: FromDishka[RunWorkflowAction],
    ) -> WorkflowRunResource:
        """Queue a workflow run and return its job identifier."""
        job_id = await action.execute(
            prompt=request.prompt,
            model=request.model,
        )
        return WorkflowRunResource(job_id=str(job_id))
