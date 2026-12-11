"""Base repository abstraction."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import (  # noqa: TC002 - Dishka reads it
    AsyncSession,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from uuid import UUID


class Repository[ModelT]:
    """Generic data-access helpers built on SQLAlchemy."""

    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        """Store the request-scoped database session."""
        self.session: AsyncSession = session

    async def find(self, identifier: int | UUID) -> ModelT | None:
        """Return the record with ``identifier`` or ``None``."""
        return await self.session.get(self.model, identifier)

    async def all(self) -> Sequence[ModelT]:
        """Return every record for the model."""
        result = await self.session.scalars(select(self.model))
        return result.all()

    async def first(self) -> ModelT | None:
        """Return the first record for the model, if any."""
        result = await self.session.scalars(select(self.model).limit(1))
        return result.first()

    async def add(self, instance: ModelT) -> ModelT:
        """Stage ``instance`` for insertion and flush its generated values."""
        return await self.save(instance)

    async def save(self, instance: ModelT) -> ModelT:
        """Stage ``instance`` for persistence and flush its changes."""
        self.session.add(instance)
        await self.session.flush()
        return instance

    async def delete(self, instance: ModelT) -> None:
        """Stage ``instance`` for deletion and flush the change."""
        await self.session.delete(instance)
        await self.session.flush()
