"""Database seeder.

This module implements the database seeder.
"""

from __future__ import annotations

from cobalt.database.seeders.seeder import Seeder
from cobalt.database.seeders.users import (  # noqa: TC001 - Dishka reads it
    UserSeeder,
)


class DatabaseSeeder(Seeder):
    """Run the application's default seeders.

    Attributes:
        users: User repository.
    """

    def __init__(self, users: UserSeeder) -> None:
        """Store the seeders to run.

        Args:
            users: User repository.
        """
        self.users = users

    async def run(self) -> None:
        """Run every default seeder.

        Every default seeder runs in declaration order.
        """
        await self.users.run()
