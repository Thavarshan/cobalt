"""Authentication guards for HTTP requests.

The ``authenticate`` route dependency and the request-scoped ``User``
provider share this module so a token is decoded exactly once per request
and every caller gets the same user.
"""

from __future__ import annotations

from fastapi import Request  # noqa: TC002 - FastAPI reads it

from cobalt.app.contracts.authenticator import Authenticator
from cobalt.app.exceptions import AuthenticationError
from cobalt.app.models.user import User


def token_from_request(request: Request) -> str:
    """Extract the bearer token from the ``Authorization`` header.

    Args:
        request: Incoming HTTP request.

    Returns:
        The bearer token from the ``Authorization`` header.
    """
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthenticationError
    return token


async def resolve_user(
    request: Request,
    auth: Authenticator,
) -> User:
    """Resolve and cache the user authenticated for ``request``.

    Args:
        request: Incoming HTTP request.
        auth: Authentication configuration.

    Returns:
        And cache the user authenticated for ``request``.
    """
    cached = getattr(request.state, "user", None)
    if isinstance(cached, User):
        return cached

    user = await auth.user_from_token(token_from_request(request))
    request.state.user = user
    return user


async def authenticate(request: Request) -> None:
    """Require a valid bearer token for the current route.

    Args:
        request: Incoming HTTP request.
    """
    auth: Authenticator = await request.state.dishka_container.get(
        Authenticator,
    )
    await resolve_user(request, auth)
