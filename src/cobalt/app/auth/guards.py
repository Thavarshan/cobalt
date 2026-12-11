"""Authentication guards for HTTP routes."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from cobalt.app.exceptions import AuthenticationError
from cobalt.app.models.user import User
from cobalt.app.services.auth import AuthService

bearer_scheme = HTTPBearer(auto_error=False)

BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(bearer_scheme),
]


def token_from_request(request: Request) -> str:
    """Extract the bearer token from the ``Authorization`` header."""
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthenticationError
    return token


async def resolve_user(request: Request, token: str) -> User:
    """Resolve (and cache) the authenticated user for ``request``."""
    cached: Any = getattr(request.state, "user", None)
    if isinstance(cached, User):
        return cached
    container: Any = request.state.dishka_container
    auth: AuthService = await container.get(AuthService)
    user = await auth.user_from_token(token)
    request.state.user = user
    return user


async def authenticate(
    request: Request,
    credentials: BearerCredentials,
) -> None:
    """Ensure the request carries a valid bearer token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError
    await resolve_user(request, credentials.credentials)
