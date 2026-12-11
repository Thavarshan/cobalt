"""Workflow controller."""

from uuid import UUID

from dishka import FromDishka

from cobalt.app.actions.run_workflow import RunWorkflowAction
from cobalt.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from cobalt.app.exceptions.workflow_run_not_found_error import (
    WorkflowRunNotFoundError,
)
from cobalt.app.http.controllers.controller import Controller
from cobalt.app.http.requests.run_workflow import RunWorkflowRequest
from cobalt.app.http.resources.workflow_run import WorkflowRunResource
from cobalt.app.models.user import User
from cobalt.app.policies.workflow_run import WorkflowRunPolicy
from cobalt.app.support.lookup import require_found


class WorkflowController(Controller):
    """Handle AI workflow run requests."""

    def __init__(self) -> None:
        """Bind the workflow run policy used for authorization."""
        self.policy = WorkflowRunPolicy()

    async def store(
        self,
        request: RunWorkflowRequest,
        current: FromDishka[User],
        action: FromDishka[RunWorkflowAction],
    ) -> WorkflowRunResource:
        """Queue a workflow run and return its run identifier."""
        run_id = await action.execute(
            prompt=request.prompt,
            model=request.model,
            user_id=current.id,
        )
        return WorkflowRunResource(run_id=str(run_id))

    async def show(
        self,
        run_id: UUID,
        current: FromDishka[User],
        runs: FromDishka[WorkflowRunRepository],
    ) -> WorkflowRunResource:
        """Show a workflow run owned by the authenticated user."""
        record = require_found(
            await runs.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        self.authorize("view", current, record)
        return WorkflowRunResource(
            run_id=str(record.id),
            status=record.status,
            prompt=record.prompt,
            model=record.model,
            response=record.response,
            error=record.error,
        )
