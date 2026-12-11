"""Immutable view of a reserved job.

This module implements the immutable view of a reserved job.
"""

from dataclasses import dataclass
from typing import Any
from uuid import UUID


@dataclass(frozen=True, slots=True)
class JobSnapshot:
    """The data a worker needs to execute a reserved job.

    Attributes:
        id: U u i d supplied by the caller.
        queue: Name of the queue.
        name: Name of the record.
        payload: Payload.
        attempts: Attempts.
        max_attempts: Max attempts.
        timeout: Timeout.
        backoff: Backoff.
    """

    id: UUID
    queue: str
    name: str
    payload: dict[str, Any]
    attempts: int
    max_attempts: int
    timeout: float | None
    backoff: tuple[float, ...]

    def retry_delay(self) -> float:
        """Return the delay before the next attempt.

        Returns:
            The delay before the next attempt.
        """
        if not self.backoff:
            return 0.0
        index = min(self.attempts - 1, len(self.backoff) - 1)
        return max(self.backoff[index], 0.0)
