"""Queued job model.

This module implements the queued job model.
"""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, Float, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from cobalt.app.concerns import HasTimestamps
from cobalt.database import Base


class JobRecord(HasTimestamps, Base):
    """A persisted job waiting for or being handled by a worker.

    Attributes:
        id: Mapped supplied by the caller.
        queue: Name of the queue.
        name: Name of the record.
        payload: Mapped supplied by the caller.
        attempts: Mapped supplied by the caller.
        max_attempts: Mapped supplied by the caller.
        available_at: Mapped supplied by the caller.
        reserved_at: Mapped supplied by the caller.
        reserved_by: Mapped supplied by the caller.
        timeout: Mapped supplied by the caller.
        backoff: Mapped supplied by the caller.
    """

    __tablename__ = "jobs"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid4,
    )
    queue: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=1)
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        index=True,
    )
    reserved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )
    reserved_by: Mapped[str | None] = mapped_column(
        String(255),
        default=None,
    )
    timeout: Mapped[float | None] = mapped_column(Float, default=None)
    backoff: Mapped[list[float]] = mapped_column(JSON, default=list)
