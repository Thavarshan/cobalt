"""Fixed-window rate limiter."""

from __future__ import annotations

import time


class RateLimiter:
    """Track request hits per key within a sliding window."""

    def __init__(self) -> None:
        """Start with no recorded hits."""
        self._hits: dict[str, list[float]] = {}

    def hit(self, key: str, limit: int, window: float) -> bool:
        """Record a hit, returning whether it is within ``limit``."""
        now = time.monotonic()
        hits = [hit for hit in self._hits.get(key, []) if hit > now - window]
        if len(hits) >= limit:
            self._hits[key] = hits
            return False
        hits.append(now)
        self._hits[key] = hits
        return True
