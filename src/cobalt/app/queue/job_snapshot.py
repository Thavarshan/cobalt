"""Immutable view of a reserved job."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID


@dataclass(frozen=True, slots=True)
class JobSnapshot:
    """The data a worker needs to execute a reserved job."""

    id: UUID
    queue: str
    name: str
    payload: dict[str, Any]
    attempts: int
    max_attempts: int
    timeout: float | None
    backoff: tuple[float, ...]
