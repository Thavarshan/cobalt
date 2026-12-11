"""Tests for database factories and seeders."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from cobalt.app.models.user import User
from cobalt.app.support.hashing import BcryptHasher, verify_password
from cobalt.database.factories.user import UserFactory
from cobalt.database.seeders.database_seeder import DatabaseSeeder
from cobalt.database.seeders.users import UserSeeder


async def count_users(session: AsyncSession) -> int:
    """Count users in the database."""
    result = await session.scalars(select(User))
    return len(result.all())


async def test_factory_make_builds_unsaved_user(
    session: AsyncSession,
) -> None:
    """Build an unsaved user with generated attributes."""
    factory = UserFactory(session, BcryptHasher())

    user = factory.make()

    assert user.name
    assert user.email.endswith("@example.com")
    assert verify_password("password", user.password)


async def test_factory_creates_users(session: AsyncSession) -> None:
    """Persist one or many users through the factory."""
    factory = UserFactory(session, BcryptHasher())

    user = await factory.create()
    many = await factory.create_many(2)

    assert user.id is not None
    assert len(many) == 2
    assert await count_users(session) == 3


async def test_user_seeder_creates_users(session: AsyncSession) -> None:
    """Seed ten users through the user seeder."""
    seeder = UserSeeder(UserFactory(session, BcryptHasher()))

    await seeder.run()

    assert await count_users(session) == 10


async def test_database_seeder_runs_user_seeder(
    session: AsyncSession,
) -> None:
    """Run the default database seeder."""
    seeder = DatabaseSeeder(
        UserSeeder(UserFactory(session, BcryptHasher())),
    )

    await seeder.run()

    assert await count_users(session) == 10
