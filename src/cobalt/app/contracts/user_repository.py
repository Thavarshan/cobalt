"""User repository contract.

This module implements the user repository contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from cobalt.app.models.user import User


@runtime_checkable
class UserRepository(Protocol):
    """Persistence operations required by the user domain.

    Implementations of this protocol provide these operations.
    """

    async def find(self, identifier: int) -> User | None:
        """Return the user with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.

        Returns:
            The user with ``identifier`` or ``None``.
        """
        ...

    async def find_by_email(self, email: str) -> User | None:
        """Return the user with ``email`` or ``None``.

        Args:
            email: Email address.

        Returns:
            The user with ``email`` or ``None``.
        """
        ...

    async def all(self) -> Sequence[User]:
        """Return every user.

        Returns:
            Every user.
        """
        ...

    async def first(self) -> User | None:
        """Return the first user, if any.

        Returns:
            The first user, if any.
        """
        ...

    async def add(self, instance: User) -> User:
        """Persist and return ``instance``.

        Args:
            instance: Model instance to persist.

        Returns:
            And return ``instance``.
        """
        ...

    async def save(self, instance: User) -> User:
        """Flush changes to ``instance`` and return it.

        Args:
            instance: Model instance to persist.

        Returns:
            Changes to ``instance`` and return it.
        """
        ...

    async def delete(self, instance: User) -> None:
        """Delete ``instance``.

        Args:
            instance: Model instance to persist.
        """
        ...

    async def email_exists(self, email: str) -> bool:
        """Report whether ``email`` is already registered.

        Args:
            email: Email address.

        Returns:
            Whether the condition holds.
        """
        ...
