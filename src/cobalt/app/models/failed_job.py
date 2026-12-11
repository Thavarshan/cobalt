"""Failed queued job model.

This module implements the failed queued job model.
"""

from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from cobalt.app.concerns import HasTimestamps
from cobalt.database import Base


class FailedJobRecord(HasTimestamps, Base):
    """A job that exhausted its attempts and was not retried.

    Attributes:
        id: Mapped supplied by the caller.
        queue: Name of the queue.
        name: Name of the record.
        payload: Mapped supplied by the caller.
        exception: Mapped supplied by the caller.
        message: Message text.
        attempts: Mapped supplied by the caller.
    """

    __tablename__ = "failed_jobs"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid4,
    )
    queue: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(255))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    exception: Mapped[str] = mapped_column(String(255))
    message: Mapped[str] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
