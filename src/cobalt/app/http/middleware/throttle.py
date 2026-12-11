"""Request throttling middleware."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, cast

from starlette.middleware.base import BaseHTTPMiddleware

from cobalt.app.exceptions.error_handler import default_error_handler
from cobalt.app.exceptions.too_many_requests_error import (
    TooManyRequestsError,
)
from cobalt.app.support.path import matches_path

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from starlette.requests import Request
    from starlette.responses import Response
    from starlette.types import ASGIApp


class ThrottleMiddleware(BaseHTTPMiddleware):
    """Limit repeated requests to configured paths per client."""

    def __init__(self, app: ASGIApp) -> None:
        """Store the hit windows for this process."""
        super().__init__(app)
        self._hits: dict[str, list[float]] = {}

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Reject clients that exceed the configured request limit."""
        config = request.app.state.config
        if not matches_path(
            request.url.path,
            config.get("http.throttle.paths", []),
        ):
            return await call_next(request)

        max_attempts = int(config.get("http.throttle.max_attempts", 5))
        window = float(config.get("http.throttle.window_seconds", 60))
        address = cast("tuple[str, int]", request.scope["client"])
        key = f"{address[0]}:{request.method}:{request.url.path}"
        now = time.monotonic()
        hits = [hit for hit in self._hits.get(key, []) if hit > now - window]
        if len(hits) >= max_attempts:
            self._hits[key] = hits
            return await default_error_handler.handle(
                request,
                TooManyRequestsError(),
            )
        hits.append(now)
        self._hits[key] = hits
        return await call_next(request)
