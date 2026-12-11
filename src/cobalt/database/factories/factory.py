"""Base model factory."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from faker import Faker
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: TC002 - Dishka reads it


class Factory[ModelT](ABC):
    """Base class for model factories."""

    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        """Store the session and a faker generator."""
        self.session: AsyncSession = session
        self.faker: Faker = Faker()

    @abstractmethod
    def definition(self) -> dict[str, Any]:
        """Return the default attributes for a model instance."""

    def make(self, **overrides: Any) -> ModelT:
        """Build an unsaved model instance."""
        attributes = {**self.definition(), **overrides}
        return self.model(**attributes)

    async def create(self, **overrides: Any) -> ModelT:
        """Persist and return a model instance."""
        instance = self.make(**overrides)
        self.session.add(instance)
        await self.session.flush()
        return instance

    async def create_many(
        self,
        count: int,
        **overrides: Any,
    ) -> list[ModelT]:
        """Persist and return ``count`` model instances."""
        return [await self.create(**overrides) for _ in range(count)]
