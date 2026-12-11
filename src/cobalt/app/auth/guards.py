"""Authentication guards for HTTP requests.

The middleware and the request-scoped ``User`` provider share this module so a
token is decoded exactly once per request and every caller gets the same user.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.exceptions import AuthenticationError
from cobalt.app.models.user import User

if TYPE_CHECKING:
    from fastapi import Request

    from cobalt.app.contracts.authenticator import Authenticator


def token_from_request(request: Request) -> str:
    """Extract the bearer token from the ``Authorization`` header."""
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthenticationError
    return token


async def resolve_user(
    request: Request,
    auth: Authenticator,
) -> User:
    """Resolve and cache the user authenticated for ``request``."""
    cached = getattr(request.state, "user", None)
    if isinstance(cached, User):
        return cached

    user = await auth.user_from_token(token_from_request(request))
    request.state.user = user
    return user
