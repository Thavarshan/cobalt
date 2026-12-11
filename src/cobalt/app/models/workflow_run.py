"""Workflow run model.

This module implements the workflow run model.
"""

from uuid import UUID, uuid4

from sqlalchemy import Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from cobalt.app.concerns import HasTimestamps
from cobalt.database import Base


class WorkflowRunRecord(HasTimestamps, Base):
    """A persisted AI workflow run and its outcome.

    Attributes:
        id: Mapped supplied by the caller.
        user_id: Identifier of the user.
        status: Mapped supplied by the caller.
        model: Model name.
        prompt: Prompt text sent to the model.
        response: Mapped supplied by the caller.
        error: Error factory or exception instance.
    """

    __tablename__ = "workflow_runs"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(32), default="queued")
    model: Mapped[str | None] = mapped_column(String(255), default=None)
    prompt: Mapped[str] = mapped_column(Text)
    response: Mapped[str | None] = mapped_column(Text, default=None)
    error: Mapped[str | None] = mapped_column(Text, default=None)
