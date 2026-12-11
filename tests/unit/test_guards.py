"""Tests for HTTP authentication guards."""

from typing import TYPE_CHECKING, cast

import pytest
from starlette.requests import Request

from cobalt.app.auth.guards import (
    authenticate,
    resolve_user,
    token_from_request,
)
from cobalt.app.contracts.authenticator import Authenticator
from cobalt.app.exceptions import AuthenticationError
from cobalt.app.models.user import User
from cobalt.app.providers.auth import AuthServiceProvider

if TYPE_CHECKING:
    from cobalt.app.services.auth import AuthService


class FakeAuth:
    """Authentication stub that resolves a fixed user."""

    def __init__(self, user: User) -> None:
        """Store the user to resolve."""
        self.user = user
        self.requested: list[str] = []

    async def user_from_token(self, token: str) -> User:
        """Record the token and return the fixed user."""
        self.requested.append(token)
        return self.user


class FakeContainer:
    """Container stub that returns a single service."""

    def __init__(self, auth: FakeAuth) -> None:
        """Store the service to return."""
        self.auth = auth

    async def get(self, dependency: type[Authenticator]) -> FakeAuth:
        """Return the stored service."""
        return self.auth


def build_user() -> User:
    """Build an unsaved user."""
    return User(
        id=1,
        name="Ada",
        email="ada@example.com",
        password="hash",
    )


def build_request(token: str | None = None) -> Request:
    """Build a request with an optional bearer token."""
    headers = []
    if token is not None:
        headers.append(
            (b"authorization", f"Bearer {token}".encode()),
        )
    return build_raw_request(headers)


def build_raw_request(
    header: str | list[tuple[bytes, bytes]] | None = None,
) -> Request:
    """Build a request from a raw authorization header."""
    headers = header if isinstance(header, list) else []
    if isinstance(header, str):
        headers = [(b"authorization", header.encode())]
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": headers,
            "query_string": b"",
        },
    )


def test_token_from_request() -> None:
    """Read the token from an authorization header."""
    assert token_from_request(build_request("abc")) == "abc"


@pytest.mark.parametrize(
    "header",
    [None, "Basic abc", "Bearer "],
)
def test_token_from_request_rejects_invalid_headers(
    header: str | None,
) -> None:
    """Reject missing, unsupported or empty bearer tokens."""
    request = build_raw_request(header)

    with pytest.raises(AuthenticationError):
        token_from_request(request)


async def test_resolve_user_caches_the_user() -> None:
    """Resolve a token once and reuse the cached user."""
    user = build_user()
    auth = FakeAuth(user)
    request = build_request("abc")

    first = await resolve_user(request, cast("Authenticator", auth))
    second = await resolve_user(request, cast("Authenticator", auth))

    assert first is user
    assert second is user
    assert auth.requested == ["abc"]


async def test_resolve_user_requires_a_token() -> None:
    """Reject a request without a bearer token."""
    auth = FakeAuth(build_user())

    with pytest.raises(AuthenticationError):
        await resolve_user(build_request(), cast("Authenticator", auth))


async def test_current_user_provider_returns_cached_user() -> None:
    """Reuse a user that the middleware already resolved."""
    user = build_user()
    auth = FakeAuth(user)
    request = build_request("abc")
    request.state.user = user
    provider = AuthServiceProvider()

    resolved = await provider.current_user(
        request,
        cast("AuthService", auth),
    )

    assert resolved is user
    assert auth.requested == []


async def test_current_user_provider_resolves_token() -> None:
    """Resolve the user from the request token when not cached."""
    user = build_user()
    auth = FakeAuth(user)
    request = build_request("abc")
    provider = AuthServiceProvider()

    resolved = await provider.current_user(
        request,
        cast("AuthService", auth),
    )

    assert resolved is user
    assert auth.requested == ["abc"]
    assert request.state.user is user


async def test_authenticate_dependency_resolves_the_user() -> None:
    """Resolve and cache the user for a valid bearer token."""
    user = build_user()
    auth = FakeAuth(user)
    request = build_request("abc")
    request.state.dishka_container = FakeContainer(auth)

    await authenticate(request)

    assert request.state.user is user
    assert auth.requested == ["abc"]


async def test_authenticate_dependency_requires_a_token() -> None:
    """Reject a request without a bearer token."""
    auth = FakeAuth(build_user())
    request = build_request()
    request.state.dishka_container = FakeContainer(auth)

    with pytest.raises(AuthenticationError):
        await authenticate(request)
