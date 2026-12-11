"""Timestamp concern for ORM models.

This module implements the timestamp concern for ORM models.
"""

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


class HasTimestamps:
    """Add ``created_at`` and ``updated_at`` columns to a model.

    Attributes:
        created_at: Mapped supplied by the caller.
        updated_at: Mapped supplied by the caller.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
