"""User repository contract."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence
    from contextlib import AbstractAsyncContextManager

    from cobalt.app.models.user import User


@runtime_checkable
class UserRepository(Protocol):
    """Persistence operations required by the user domain."""

    def transaction(self) -> AbstractAsyncContextManager[None]:
        """Run the block in a database transaction, committing on success."""

    async def find(self, identifier: int) -> User | None:
        """Return the user with ``identifier`` or ``None``."""

    async def find_by_email(self, email: str) -> User | None:
        """Return the user with ``email`` or ``None``."""

    async def all(self) -> Sequence[User]:
        """Return every user."""

    async def first(self) -> User | None:
        """Return the first user, if any."""

    async def add(self, instance: User) -> User:
        """Persist and return ``instance``."""

    async def save(self, instance: User) -> User:
        """Flush changes to ``instance`` and return it."""

    async def delete(self, instance: User) -> None:
        """Delete ``instance``."""

    async def email_exists(self, email: str) -> bool:
        """Report whether ``email`` is already registered."""
