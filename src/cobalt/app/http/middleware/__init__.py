"""HTTP middleware."""

from __future__ import annotations

from starlette.middleware.base import BaseHTTPMiddleware

from cobalt.app.http.middleware.authenticate import AuthenticateMiddleware
from cobalt.app.http.middleware.cors import CorsMiddleware
from cobalt.app.http.middleware.force_json import ForceJsonMiddleware
from cobalt.app.http.middleware.profiling import ProfilingMiddleware
from cobalt.app.http.middleware.request_log import RequestLogMiddleware
from cobalt.app.http.middleware.throttle import ThrottleMiddleware

MiddlewareClass = type[BaseHTTPMiddleware] | type[CorsMiddleware]


def default_middleware() -> tuple[MiddlewareClass, ...]:
    """Return the application middleware stack, outermost last."""
    return (
        AuthenticateMiddleware,
        ForceJsonMiddleware,
        RequestLogMiddleware,
        ProfilingMiddleware,
        ThrottleMiddleware,
        CorsMiddleware,
    )


__all__ = [
    "AuthenticateMiddleware",
    "CorsMiddleware",
    "ForceJsonMiddleware",
    "MiddlewareClass",
    "ProfilingMiddleware",
    "RequestLogMiddleware",
    "ThrottleMiddleware",
    "default_middleware",
]
