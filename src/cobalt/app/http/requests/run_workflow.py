"""Run workflow request payload."""

from pydantic import BaseModel, Field


class RunWorkflowRequest(BaseModel):
    """Validated payload for queueing a workflow run."""

    prompt: str = Field(min_length=1, max_length=4000)
    model: str | None = Field(default=None, max_length=255)
