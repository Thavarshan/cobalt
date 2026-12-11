"""Workflow run resource."""

from pydantic import BaseModel


class WorkflowRunResource(BaseModel):
    """Serialised queued workflow run."""

    job_id: str
