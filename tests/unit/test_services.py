"""Tests for the user service."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from cobalt.app.events import UserDeleted, UserRegistered, UserUpdated
from cobalt.app.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    UserNotFoundError,
)
from cobalt.app.support.hashing import verify_password
from tests.unit.fakes import RecordingDispatcher, build_user_service


async def test_list_and_first_when_empty(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Report an empty collection and a missing first user."""
    service = build_user_service(session, dispatcher)

    assert list(await service.list()) == []
    with pytest.raises(UserNotFoundError):
        await service.first()


async def test_create_and_get(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create a user, hash its password and read it back."""
    service = build_user_service(session, dispatcher)

    user = await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    assert user.id is not None
    assert verify_password("password123", user.password)
    assert await service.get(user.id) is user
    assert await service.first() is user
    assert list(await service.list()) == [user]
    event = dispatcher.events[-1]
    assert isinstance(event, UserRegistered)
    assert event.email == "ada@example.com"


async def test_create_rejects_duplicate_email(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Refuse to register an email address twice."""
    service = build_user_service(session, dispatcher)
    await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    with pytest.raises(EmailAlreadyRegisteredError):
        await service.create(
            name="Grace",
            email="ada@example.com",
            password="password123",
        )

    assert len(dispatcher.events) == 1


async def test_create_maps_duplicate_race_to_registered_error(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Report a lost check-then-insert race as a duplicate email."""
    service = build_user_service(session, dispatcher)
    await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    async def email_missing(email: str) -> bool:
        return False

    monkeypatch.setattr(service.users, "email_exists", email_missing)

    with pytest.raises(EmailAlreadyRegisteredError):
        await service.create(
            name="Grace",
            email="ada@example.com",
            password="password123",
        )


async def test_revoke_tokens_increments_version(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Invalidate outstanding tokens by bumping the token version."""
    service = build_user_service(session, dispatcher)
    user = await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    await service.revoke_tokens(user.id)

    assert user.token_version == 1


async def test_get_unknown_user(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Raise when a user identifier does not exist."""
    service = build_user_service(session, dispatcher)

    with pytest.raises(UserNotFoundError):
        await service.get(99)


async def test_update_fields(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Update a user's name, email and password."""
    service = build_user_service(session, dispatcher)
    user = await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    updated = await service.update(
        user.id,
        name="Ada Lovelace",
        email="ada.lovelace@example.com",
        password="new-password",
    )

    assert updated.name == "Ada Lovelace"
    assert updated.email == "ada.lovelace@example.com"
    assert updated.token_version == 1
    assert verify_password("new-password", updated.password)
    event = dispatcher.events[-1]
    assert isinstance(event, UserUpdated)
    assert event.name == "Ada Lovelace"


async def test_update_allows_same_email(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Allow updates that keep the current email address."""
    service = build_user_service(session, dispatcher)
    user = await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    updated = await service.update(user.id, email="ada@example.com")

    assert updated.email == "ada@example.com"


async def test_update_rejects_duplicate_email(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Refuse to move a user onto another user's email."""
    service = build_user_service(session, dispatcher)
    first = await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    await service.create(
        name="Grace",
        email="grace@example.com",
        password="password123",
    )

    with pytest.raises(EmailAlreadyRegisteredError):
        await service.update(first.id, email="grace@example.com")


async def test_update_unknown_user(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Raise when updating a missing user."""
    service = build_user_service(session, dispatcher)

    with pytest.raises(UserNotFoundError):
        await service.update(99, name="Nobody")


async def test_delete_user(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Delete an existing user."""
    service = build_user_service(session, dispatcher)
    user = await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    await service.delete(user.id)

    with pytest.raises(UserNotFoundError):
        await service.get(user.id)
    event = dispatcher.events[-1]
    assert isinstance(event, UserDeleted)
    assert event.email == "ada@example.com"


async def test_delete_unknown_user(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Raise when deleting a missing user."""
    service = build_user_service(session, dispatcher)

    with pytest.raises(UserNotFoundError):
        await service.delete(99)


async def test_authenticate_success(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Return the user when the credentials match."""
    service = build_user_service(session, dispatcher)
    user = await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    assert (
        await service.authenticate(
            email="ada@example.com",
            password="password123",
        )
        is user
    )


async def test_authenticate_wrong_password(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a valid email with the wrong password."""
    service = build_user_service(session, dispatcher)
    await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    with pytest.raises(InvalidCredentialsError):
        await service.authenticate(
            email="ada@example.com",
            password="wrong-password",
        )


async def test_authenticate_unknown_email(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject credentials for an unknown email."""
    service = build_user_service(session, dispatcher)

    with pytest.raises(InvalidCredentialsError):
        await service.authenticate(
            email="missing@example.com",
            password="password123",
        )
