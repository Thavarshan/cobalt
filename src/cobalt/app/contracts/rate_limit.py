"""Rate limiter contract."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class RateLimiter(Protocol):
    """Record request hits against a fixed-window limit."""

    async def hit(self, key: str, limit: int, window: float) -> bool:
        """Record a hit, returning whether it is within ``limit``."""
