"""Rate limiter contract.

This module implements the rate limiter contract.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class RateLimiter(Protocol):
    """Record request hits against a fixed-window limit.

    Implementations of this protocol provide these operations.
    """

    async def hit(self, key: str, limit: int, window: float) -> bool:
        """Record a hit, returning whether it is within ``limit``.

        Args:
            key: Lookup key.
            limit: Maximum number of records allowed.
            window: Window size in seconds.

        Returns:
            A hit, returning whether it is within ``limit``.
        """
        ...
