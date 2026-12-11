"""Tests for the repository layer."""

from sqlalchemy.ext.asyncio import AsyncSession

from cobalt.app.models.user import User
from cobalt.app.repositories.user import SqlUserRepository


async def test_add_flushes_generated_values(session: AsyncSession) -> None:
    """Flush a new record so generated columns are populated."""
    repository = SqlUserRepository(session)

    user = await repository.add(
        User(name="Ada", email="ada@example.com", password="hash"),
    )

    assert user.id is not None
    assert await repository.find(user.id) is user


async def test_all_and_first(session: AsyncSession) -> None:
    """Read every record and the first record."""
    repository = SqlUserRepository(session)
    assert await repository.first() is None

    first = await repository.add(
        User(name="Ada", email="ada@example.com", password="hash"),
    )
    second = await repository.add(
        User(name="Grace", email="grace@example.com", password="hash"),
    )

    records = await repository.all()

    assert {record.email for record in records} == {
        "ada@example.com",
        "grace@example.com",
    }
    assert await repository.first() is not None
    assert {first.id, second.id} == {record.id for record in records}


async def test_find_by_email_and_exists(session: AsyncSession) -> None:
    """Look users up by their email address."""
    repository = SqlUserRepository(session)
    user = await repository.add(
        User(name="Ada", email="ada@example.com", password="hash"),
    )

    assert await repository.find_by_email("ada@example.com") is user
    assert await repository.email_exists("ada@example.com")
    assert await repository.find_by_email("missing@example.com") is None
    assert not await repository.email_exists("missing@example.com")


async def test_delete_removes_record(session: AsyncSession) -> None:
    """Delete a record from the database."""
    repository = SqlUserRepository(session)
    user = await repository.add(
        User(name="Ada", email="ada@example.com", password="hash"),
    )

    await repository.delete(user)
    await session.flush()

    assert await repository.find(user.id) is None
