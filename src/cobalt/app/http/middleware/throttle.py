"""Request throttling dependency."""

from __future__ import annotations

from typing import cast

from fastapi import Request  # noqa: TC002 - FastAPI reads it

from cobalt.app.exceptions.too_many_requests_error import (
    TooManyRequestsError,
)
from cobalt.app.support.ratelimit import RateLimiter


async def throttle(request: Request) -> None:
    """Reject clients that exceed the configured request limit."""
    limiter = getattr(request.app.state, "rate_limiter", None)
    if limiter is None:
        limiter = RateLimiter()
        request.app.state.rate_limiter = limiter

    config = request.app.state.config
    address = cast("tuple[str, int]", request.scope["client"])
    key = f"{address[0]}:{request.method}:{request.url.path}"
    allowed = limiter.hit(
        key,
        int(config.get("http.throttle.max_attempts", 5)),
        float(config.get("http.throttle.window_seconds", 60)),
    )
    if not allowed:
        raise TooManyRequestsError
