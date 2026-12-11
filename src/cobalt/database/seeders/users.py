"""User seeder."""

from __future__ import annotations

from cobalt.app.contracts.seeder import Seeder
from cobalt.database.factories.user import (  # noqa: TC001 - Dishka reads it
    UserFactory,
)


class UserSeeder(Seeder):
    """Seed the users table."""

    def __init__(self, users: UserFactory) -> None:
        """Store the user factory."""
        self.users = users

    async def run(self) -> None:
        """Create a batch of users."""
        await self.users.create_many(10)
