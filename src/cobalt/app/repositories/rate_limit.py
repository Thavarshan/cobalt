"""SQLAlchemy rate limit repository.

This module implements the sQLAlchemy rate limit repository.
"""

from datetime import UTC, datetime, timedelta
from typing import cast

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from cobalt.app.contracts.rate_limit import RateLimiter
from cobalt.app.models.rate_limit import RateLimitRecord
from cobalt.app.repositories.repository import Repository


class SqlRateLimitRepository(Repository[RateLimitRecord], RateLimiter):
    """Persist fixed-window request counters shared across workers.

    The fixed-window request counters shared across workers is persisted.
    """

    model = RateLimitRecord

    async def find_by_key(self, key: str) -> RateLimitRecord | None:
        """Return the counter for ``key`` or ``None``.

        Args:
            key: Lookup key.

        Returns:
            The counter for ``key`` or ``None``.
        """
        result = await self.session.scalars(
            select(RateLimitRecord).where(RateLimitRecord.key == key),
        )
        return result.first()

    async def hit(self, key: str, limit: int, window: float) -> bool:
        """Record a hit, returning whether it is within ``limit``.

        Args:
            key: Lookup key.
            limit: Maximum number of records allowed.
            window: Window size in seconds.

        Returns:
            A hit, returning whether it is within ``limit``.
        """
        now = datetime.now(UTC)
        record = await self.find_by_key(key)
        if record is None:
            try:
                await self.save(
                    RateLimitRecord(
                        key=key,
                        count=1,
                        window_started_at=now,
                    ),
                )
            except IntegrityError:
                await self.session.rollback()
                record = cast(
                    "RateLimitRecord",
                    await self.find_by_key(key),
                )
            else:
                return True
        window_started = record.window_started_at.replace(tzinfo=UTC)
        if window_started <= now - timedelta(seconds=window):
            record.count = 1
            record.window_started_at = now
            await self.save(record)
            return True
        if record.count >= limit:
            return False
        record.count += 1
        await self.save(record)
        return True
