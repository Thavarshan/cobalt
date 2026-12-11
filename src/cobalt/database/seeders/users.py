"""User seeder.

This module implements the user seeder.
"""

from __future__ import annotations

from cobalt.database.factories.user import (  # noqa: TC001 - Dishka reads it
    UserFactory,
)
from cobalt.database.seeders.seeder import Seeder


class UserSeeder(Seeder):
    """Seed the users table.

    Attributes:
        users: User repository.
    """

    def __init__(self, users: UserFactory) -> None:
        """Store the user factory.

        Args:
            users: User repository.
        """
        self.users = users

    async def run(self) -> None:
        """Create a batch of users.

        The batch of users is created.
        """
        await self.users.create_many(10)
