"""SQLAlchemy rate limit repository."""

from datetime import UTC, datetime, timedelta
from typing import cast

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from cobalt.app.contracts.rate_limit import RateLimiter
from cobalt.app.models.rate_limit import RateLimitRecord
from cobalt.app.repositories.repository import Repository


class SqlRateLimitRepository(Repository[RateLimitRecord], RateLimiter):
    """Persist fixed-window request counters shared across workers."""

    model = RateLimitRecord

    async def find_by_key(self, key: str) -> RateLimitRecord | None:
        """Return the counter for ``key`` or ``None``."""
        result = await self.session.scalars(
            select(RateLimitRecord).where(RateLimitRecord.key == key),
        )
        return result.first()

    async def hit(self, key: str, limit: int, window: float) -> bool:
        """Record a hit, returning whether it is within ``limit``."""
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
                return True
            except IntegrityError:
                await self.session.rollback()
                record = cast(
                    "RateLimitRecord",
                    await self.find_by_key(key),
                )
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
