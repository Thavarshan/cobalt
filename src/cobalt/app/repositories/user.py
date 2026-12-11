"""SQLAlchemy user repository.

This module implements the sQLAlchemy user repository.
"""

from __future__ import annotations

from sqlalchemy import select

from cobalt.app.contracts.user_repository import UserRepository
from cobalt.app.models.user import User
from cobalt.app.repositories.repository import Repository


class SqlUserRepository(Repository[User], UserRepository):
    """SQLAlchemy persistence operations for users.

    This class provides sQLAlchemy persistence operations for users.
    """

    model = User

    async def find_by_email(self, email: str) -> User | None:
        """Return the user with ``email`` or ``None``.

        Args:
            email: Email address.

        Returns:
            The user with ``email`` or ``None``.
        """
        result = await self.session.scalars(
            select(User).where(User.email == email),
        )
        return result.one_or_none()

    async def email_exists(self, email: str) -> bool:
        """Report whether ``email`` is already registered.

        Args:
            email: Email address.

        Returns:
            Whether the condition holds.
        """
        return await self.find_by_email(email) is not None
