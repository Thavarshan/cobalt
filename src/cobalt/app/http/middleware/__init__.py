"""HTTP middleware.

This module implements the hTTP middleware.
"""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware

from cobalt.app.http.middleware.cors import CorsMiddleware
from cobalt.app.http.middleware.force_json import ForceJsonMiddleware
from cobalt.app.http.middleware.profiling import ProfilingMiddleware
from cobalt.app.http.middleware.request_log import RequestLogMiddleware

MiddlewareClass = type[BaseHTTPMiddleware] | type[CorsMiddleware]


def default_middleware() -> tuple[MiddlewareClass, ...]:
    """Return the global middleware stack, outermost last.

    Authentication and throttling are route middleware instead: routes
    declare them with ``.middleware(authenticate, throttle)``, mirroring
    Laravel's per-route middleware.
    """
    return (
        ForceJsonMiddleware,
        RequestLogMiddleware,
        ProfilingMiddleware,
        CorsMiddleware,
    )


__all__ = [
    "CorsMiddleware",
    "ForceJsonMiddleware",
    "MiddlewareClass",
    "ProfilingMiddleware",
    "RequestLogMiddleware",
    "default_middleware",
]
