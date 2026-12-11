"""Request profiling middleware.

This module implements the request profiling middleware.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

import structlog
from starlette.middleware.base import BaseHTTPMiddleware

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from starlette.requests import Request
    from starlette.responses import Response

logger = structlog.get_logger(__name__)


class ProfilingMiddleware(BaseHTTPMiddleware):
    """Measure request duration and expose it as a timing header.

    This class measures request duration and expose it as a timing header.
    """

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Time the request and attach a ``Server-Timing`` header.

        Args:
            request: Incoming HTTP request.
            call_next: Next middleware in the chain.

        Returns:
            The request and attach a ``Server-Timing`` header.
        """
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000
        config = request.app.state.config
        if config.get_bool("http.profiling.enabled", default=True):
            header = config.get_str("http.profiling.header", "Server-Timing")
            timing = f"app;dur={duration_ms:.2f}"
            existing = response.headers.get(header)
            response.headers[header] = (
                f"{existing}, {timing}" if existing else timing
            )
        slow_request_ms = config.get_float(
            "http.profiling.slow_request_ms",
            500,
        )
        if duration_ms >= slow_request_ms:
            logger.warning(
                "slow_request",
                method=request.method,
                path=request.url.path,
                duration_ms=round(duration_ms, 2),
            )
        return response
