"""Request throttling dependency."""

from __future__ import annotations

from typing import cast

from fastapi import Request  # noqa: TC002 - FastAPI reads it
from sqlalchemy.ext.asyncio import AsyncSession

from cobalt.app.exceptions.too_many_requests_error import (
    TooManyRequestsError,
)
from cobalt.app.repositories.rate_limit import SqlRateLimitRepository


async def throttle(request: Request) -> None:
    """Reject clients that exceed the configured request limit."""
    config = request.app.state.config
    session: AsyncSession = await request.state.dishka_container.get(
        AsyncSession,
    )
    limiter = SqlRateLimitRepository(session)
    address = cast("tuple[str, int]", request.scope["client"])
    key = f"{address[0]}:{request.method}:{request.url.path}"
    allowed = await limiter.hit(
        key,
        int(config.get("http.throttle.max_attempts", 5)),
        float(config.get("http.throttle.window_seconds", 60)),
    )
    if not allowed:
        raise TooManyRequestsError
