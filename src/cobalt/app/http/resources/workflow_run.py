"""Workflow run resource."""

from pydantic import BaseModel


class WorkflowRunResource(BaseModel):
    """Serialised workflow run."""

    run_id: str
    status: str | None = None
    prompt: str | None = None
    model: str | None = None
    response: str | None = None
    error: str | None = None
