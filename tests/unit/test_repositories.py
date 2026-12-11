"""Tests for the repository layer."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from cobalt.app.models.rate_limit import RateLimitRecord
from cobalt.app.models.user import User
from cobalt.app.repositories.rate_limit import SqlRateLimitRepository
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


async def test_rate_limit_hit_blocks_after_the_limit(
    session: AsyncSession,
) -> None:
    """Allow hits up to the limit and reject the next one."""
    repository = SqlRateLimitRepository(session)

    assert await repository.hit("key", 2, 60.0)
    assert await repository.hit("key", 2, 60.0)
    assert not await repository.hit("key", 2, 60.0)


async def test_rate_limit_hit_resets_expired_windows(
    session: AsyncSession,
) -> None:
    """Start a fresh window once the previous one has expired."""
    repository = SqlRateLimitRepository(session)
    assert await repository.hit("key", 1, 60.0)

    record = await repository.find_by_key("key")
    assert record is not None
    record.window_started_at = datetime.now(UTC) - timedelta(seconds=120)
    await session.flush()

    assert await repository.hit("key", 1, 60.0)


async def test_rate_limit_hit_recovers_from_create_race(
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Increment the existing counter when a concurrent create wins."""
    repository = SqlRateLimitRepository(session)
    await repository.save(
        RateLimitRecord(
            key="race",
            count=1,
            window_started_at=datetime.now(UTC),
        ),
    )
    await session.commit()

    real_find = repository.find_by_key
    calls = {"count": 0}

    async def flaky_find(key: str) -> RateLimitRecord | None:
        calls["count"] += 1
        if calls["count"] == 1:
            return None
        return await real_find(key)

    monkeypatch.setattr(repository, "find_by_key", flaky_find)

    assert await repository.hit("race", 5, 60.0)

    record = await repository.find_by_key("race")
    assert record is not None
    assert record.count == 2


async def test_transaction_commits_on_success(
    session: AsyncSession,
) -> None:
    """Persist writes made inside the transaction block."""
    repository = SqlUserRepository(session)

    async with repository.transaction():
        await repository.add(
            User(name="Ada", email="ada@example.com", password="hash"),
        )

    assert await repository.find_by_email("ada@example.com") is not None


async def test_transaction_rolls_back_on_error(
    session: AsyncSession,
) -> None:
    """Discard writes made inside a failed transaction block."""
    repository = SqlUserRepository(session)

    async def act() -> None:
        """Add a user inside a transaction, then fail."""
        async with repository.transaction():
            await repository.add(
                User(name="Ada", email="ada@example.com", password="hash"),
            )
            raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        await act()

    assert await repository.find_by_email("ada@example.com") is None
