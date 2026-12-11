"""Request throttling dependency.

This module implements the request throttling dependency.
"""

from __future__ import annotations

from typing import cast

from fastapi import Request  # noqa: TC002 - FastAPI reads it

from cobalt.app.contracts.rate_limit import RateLimiter
from cobalt.app.exceptions.too_many_requests_error import (
    TooManyRequestsError,
)


async def throttle(request: Request) -> None:
    """Reject clients that exceed the configured request limit.

    Args:
        request: Incoming HTTP request.
    """
    config = request.app.state.config
    limiter: RateLimiter = await request.state.dishka_container.get(
        RateLimiter,
    )
    address = cast("tuple[str, int]", request.scope["client"])
    key = f"{address[0]}:{request.method}:{request.url.path}"
    allowed = await limiter.hit(
        key,
        config.get_int("http.throttle.max_attempts", 5),
        config.get_float("http.throttle.window_seconds", 60),
    )
    if not allowed:
        raise TooManyRequestsError
