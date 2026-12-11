"""Queued job base class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, ClassVar, Self

from pydantic import BaseModel, ConfigDict


class Job(BaseModel, ABC):
    """A unit of work that can be queued and executed by a worker."""

    model_config = ConfigDict(extra="forbid")

    queue: ClassVar[str] = "default"
    tries: ClassVar[int] = 1
    backoff: ClassVar[tuple[float, ...]] = (0.0,)
    timeout: ClassVar[float | None] = None

    @abstractmethod
    async def handle(self) -> None:
        """Perform the job."""

    @classmethod
    def path(cls) -> str:
        """Return the import path used to resolve this job."""
        return f"{cls.__module__}:{cls.__qualname__}"

    def payload(self) -> dict[str, Any]:
        """Serialise the job's data for storage."""
        return self.model_dump(mode="json")

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> Self:
        """Rebuild a job from stored ``payload``."""
        return cls.model_validate(payload)
