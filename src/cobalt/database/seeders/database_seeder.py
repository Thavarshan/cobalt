"""Database seeder."""

from __future__ import annotations

from cobalt.database.seeders.seeder import Seeder
from cobalt.database.seeders.users import (  # noqa: TC001 - Dishka reads it
    UserSeeder,
)


class DatabaseSeeder(Seeder):
    """Run the application's default seeders."""

    def __init__(self, users: UserSeeder) -> None:
        """Store the seeders to run."""
        self.users = users

    async def run(self) -> None:
        """Run every default seeder."""
        await self.users.run()
