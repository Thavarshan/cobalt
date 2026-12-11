"""Tests for single-purpose actions."""

from sqlalchemy.ext.asyncio import AsyncSession

from cobalt.app.actions.create_user import CreateUserAction
from cobalt.app.actions.delete_user import DeleteUserAction
from cobalt.app.actions.login import LoginUserAction
from cobalt.app.actions.register_user import RegisterUserAction
from cobalt.app.actions.update_user import UpdateUserAction
from cobalt.app.http.requests.login_user import LoginUserRequest
from cobalt.app.http.requests.store_user import StoreUserRequest
from cobalt.app.http.requests.update_user import UpdateUserRequest
from cobalt.config import Config
from tests.unit.fakes import (
    RecordingDispatcher,
    build_auth_service,
    build_user_service,
)


async def test_create_user_action(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create a user from a validated request."""
    action = CreateUserAction(build_user_service(session, dispatcher))

    user = await action.execute(
        StoreUserRequest(
            name="Ada",
            email="ada@example.com",
            password="password123",
        ),
    )

    assert user.email == "ada@example.com"


async def test_update_user_action(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Update a user from a validated request."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    action = UpdateUserAction(users)

    updated = await action.execute(
        user.id,
        UpdateUserRequest(name="Ada Lovelace"),
    )

    assert updated.name == "Ada Lovelace"


async def test_delete_user_action(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Delete a user by identifier."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    action = DeleteUserAction(users)

    await action.execute(user.id)

    assert list(await users.list()) == []


async def test_register_user_action(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Register a user and return a token."""
    action = RegisterUserAction(
        build_auth_service(session, jwt_config, dispatcher),
    )

    result = await action.execute(
        StoreUserRequest(
            name="Ada",
            email="ada@example.com",
            password="password123",
        ),
    )

    assert result.user.email == "ada@example.com"
    assert result.token


async def test_login_user_action(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Log a registered user in."""
    auth = build_auth_service(session, jwt_config, dispatcher)
    await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    action = LoginUserAction(auth)

    result = await action.execute(
        LoginUserRequest(
            email="ada@example.com",
            password="password123",
        ),
    )

    assert result.token
