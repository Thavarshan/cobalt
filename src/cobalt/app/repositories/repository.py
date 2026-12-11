"""Base repository abstraction.

This module implements the base repository abstraction.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import (  # noqa: TC002 - Dishka reads it
    AsyncSession,
)

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Sequence
    from uuid import UUID


class Repository[ModelT]:
    """Generic data-access helpers built on SQLAlchemy.

    Write methods (:meth:`add`, :meth:`save`, :meth:`delete`) each run in
    a transaction via :meth:`transaction`; reads participate in the
    caller's transaction (the request-scoped session).
    """

    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        """Store the request-scoped database session.

        Args:
            session: Database session.
        """
        self.session: AsyncSession = session

    @asynccontextmanager
    async def transaction(self) -> AsyncGenerator[None, None]:
        """Run the block in a database transaction.

        Commits on success and rolls back on error. Nested calls use a
        SAVEPOINT, mirroring Laravel's ``DB::transaction`` nesting:

        ```python
        async with repository.transaction():
            await repository.add(user)
        ```
        """
        if self.session.in_transaction():
            async with self.session.begin_nested():
                yield
        else:
            async with self.session.begin():
                yield

    async def find(self, identifier: int | UUID) -> ModelT | None:
        """Return the record with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.

        Returns:
            The record with ``identifier`` or ``None``.
        """
        return await self.session.get(self.model, identifier)

    async def all(self) -> Sequence[ModelT]:
        """Return every record for the model.

        Returns:
            Every record for the model.
        """
        result = await self.session.scalars(select(self.model))
        return result.all()

    async def first(self) -> ModelT | None:
        """Return the first record for the model, if any.

        Returns:
            The first record for the model, if any.
        """
        result = await self.session.scalars(select(self.model).limit(1))
        return result.first()

    async def add(self, instance: ModelT) -> ModelT:
        """Stage ``instance`` for insertion and flush its generated values.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance`` for insertion and flush its generated values.
        """
        async with self.transaction():
            return await self.save(instance)

    async def save(self, instance: ModelT) -> ModelT:
        """Stage ``instance`` for persistence and flush its changes.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance`` for persistence and flush its changes.
        """
        async with self.transaction():
            self.session.add(instance)
            await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def delete(self, instance: ModelT) -> None:
        """Stage ``instance`` for deletion and flush the change.

        Args:
            instance: Model instance to persist.
        """
        async with self.transaction():
            await self.session.delete(instance)
            await self.session.flush()
