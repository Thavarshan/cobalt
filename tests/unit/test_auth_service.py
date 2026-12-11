"""Tests for the authentication service."""

# PyJWT overloads are partially unknown under strict mode.
# pyright: reportUnknownMemberType=false

import jwt
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from cobalt.app.auth.jwt import JwtService
from cobalt.app.events import UserAuthenticated, UserLoggedOut, UserRegistered
from cobalt.app.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidTokenError,
)
from cobalt.config import Config
from tests.unit.fakes import RecordingDispatcher, build_auth_service


async def test_register_returns_user_and_token(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Register a user and issue a token for their identifier."""
    service = build_auth_service(session, jwt_config, dispatcher)

    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    payload = JwtService(jwt_config).decode(result.token)
    assert result.user.id is not None
    assert payload["sub"] == str(result.user.id)
    assert result.expires_in == 3600
    assert isinstance(dispatcher.events[-1], UserRegistered)


async def test_register_rejects_duplicate_email(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Refuse to register an existing email address."""
    service = build_auth_service(session, jwt_config, dispatcher)
    await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    with pytest.raises(EmailAlreadyRegisteredError):
        await service.register(
            name="Grace",
            email="ada@example.com",
            password="password123",
        )


async def test_login_returns_token(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Authenticate valid credentials and issue a token."""
    service = build_auth_service(session, jwt_config, dispatcher)
    registered = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    result = await service.login(
        email="ada@example.com",
        password="password123",
    )

    assert result.user.id == registered.user.id
    assert result.token
    event = dispatcher.events[-1]
    assert isinstance(event, UserAuthenticated)
    assert event.email == "ada@example.com"


async def test_login_rejects_bad_credentials(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Refuse a login with the wrong password."""
    service = build_auth_service(session, jwt_config, dispatcher)
    await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    recorded = len(dispatcher.events)

    with pytest.raises(InvalidCredentialsError):
        await service.login(
            email="ada@example.com",
            password="wrong-password",
        )

    assert len(dispatcher.events) == recorded


async def test_logout_dispatches_event(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Dispatch a logout event for the authenticated user."""
    service = build_auth_service(session, jwt_config, dispatcher)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    await service.logout(result.user)

    event = dispatcher.events[-1]
    assert isinstance(event, UserLoggedOut)
    assert event.user_id == result.user.id

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(result.token)


async def test_user_from_token(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Resolve the user referenced by a valid token."""
    service = build_auth_service(session, jwt_config, dispatcher)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    user = await service.user_from_token(result.token)

    assert user.id == result.user.id


async def test_user_from_token_rejects_unknown_user(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a token whose subject no longer exists."""
    service = build_auth_service(session, jwt_config, dispatcher)
    token, _ = JwtService(jwt_config).encode(99)

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(token)


async def test_user_from_token_rejects_missing_subject(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a token without a subject claim."""
    service = build_auth_service(session, jwt_config, dispatcher)
    token = jwt.encode(
        {"iss": "cobalt"},
        "test-secret-test-secret-test-secret",
        algorithm="HS256",
    )

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(token)


async def test_user_from_token_rejects_stale_token_version(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a token whose version no longer matches the user."""
    service = build_auth_service(session, jwt_config, dispatcher)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    token, _ = JwtService(jwt_config).encode(result.user.id, version=99)

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(token)


async def test_user_from_token_rejects_non_integer_version(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a token whose version claim is not an integer."""
    service = build_auth_service(session, jwt_config, dispatcher)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    token = jwt.encode(
        {"sub": str(result.user.id), "ver": "current", "iss": "cobalt"},
        "test-secret-test-secret-test-secret",
        algorithm="HS256",
    )

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(token)
