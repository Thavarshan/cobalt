"""User factory.

This module implements the user factory.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession  # noqa: TC002 - Dishka reads it

from cobalt.app.contracts.hasher import Hasher  # noqa: TC001 - Dishka reads it
from cobalt.app.models.user import User
from cobalt.database.factories.factory import Factory


class UserFactory(Factory[User]):
    """Build user model instances.

    Attributes:
        session: Database session.
        hasher: Password hasher.
    """

    model = User

    def __init__(self, session: AsyncSession, hasher: Hasher) -> None:
        """Store the session, hasher and faker generator.

        Args:
            session: Database session.
            hasher: Password hasher.
        """
        super().__init__(session)
        self.hasher = hasher

    def definition(self) -> dict[str, Any]:
        """Return default attributes for a user.

        Returns:
            Default attributes for a user.
        """
        return {
            "name": self.faker.name(),
            "email": f"{uuid4().hex}@example.com",
            "password": self.hasher.hash("password"),
        }
