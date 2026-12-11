"""Base domain event.

This module implements the base domain event.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True, kw_only=True)
class Event:
    """Base class for every domain event.

    Attributes:
        occurred_at: Occurred at.
    """

    occurred_at: datetime = field(
        default_factory=lambda: datetime.now(UTC),
    )

    @property
    def event_name(self) -> str:
        """Return the event name used by logs and broadcasts.

        Returns:
            The event name used by logs and broadcasts.
        """
        return type(self).__name__
