"""Rate limit model.

This module implements the rate limit model.
"""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from cobalt.database import Base


class RateLimitRecord(Base):
    """A fixed-window request counter for one client key.

    Attributes:
        key: Lookup key.
        count: Current counter value.
        window_started_at: Start of the current window.
    """

    __tablename__ = "rate_limits"

    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, default=0)
    window_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )
