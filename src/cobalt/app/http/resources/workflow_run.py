"""Workflow run resource.

This module implements the workflow run resource.
"""

from pydantic import BaseModel


class WorkflowRunResource(BaseModel):
    """Serialised workflow run.

    Attributes:
        run_id: Identifier of the workflow run.
        status: Status.
        prompt: Prompt text sent to the model.
        model: Model name.
        response: Response.
        error: Error factory or exception instance.
    """

    run_id: str
    status: str | None = None
    prompt: str | None = None
    model: str | None = None
    response: str | None = None
    error: str | None = None
