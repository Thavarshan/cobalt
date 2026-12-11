"""Tests for service providers."""

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from cobalt.app.auth.jwt import JwtService
from cobalt.app.broadcasting import LogBroadcaster
from cobalt.app.contracts import (
    Authenticator,
    Broadcaster,
    EventDispatcher,
    Mailer,
    Notifier,
    TokenService,
    UserManager,
    UserRepository,
)
from cobalt.app.events import (
    SyncEventDispatcher,
    UserAuthenticated,
    UserRegistered,
)
from cobalt.app.listeners import (
    BroadcastUserEvent,
    LogUserEvent,
    NotifyAccountChange,
    SendAccountDeletedEmail,
    SendAccountUpdatedEmail,
    SendWelcomeEmail,
)
from cobalt.app.mail import LogMailer
from cobalt.app.models.user import User
from cobalt.app.notifications import LogNotifier
from cobalt.app.providers.app import AppServiceProvider
from cobalt.app.providers.auth import AuthServiceProvider
from cobalt.app.providers.database import DatabaseServiceProvider
from cobalt.app.providers.events import EventServiceProvider
from cobalt.app.repositories.user import SqlUserRepository
from cobalt.app.services.auth import AuthService
from cobalt.app.services.user import UserService
from cobalt.app.support.hashing import BcryptHasher
from cobalt.bootstrap import create_container
from cobalt.config import Config, load_config
from tests.unit.fakes import (
    RecordingBroadcaster,
    RecordingDispatcher,
    RecordingMailer,
    RecordingNotifier,
    build_auth_service,
    build_user_service,
)


def test_app_provider_returns_config() -> None:
    """Provide the loaded configuration repository."""
    provider = AppServiceProvider()

    config = provider.config()

    assert config.get("app.name") == "Cobalt"


def test_app_provider_returns_hasher() -> None:
    """Provide a working password hasher."""
    hasher = AppServiceProvider().hasher()

    assert isinstance(hasher, BcryptHasher)
    assert hasher.verify("secret", hasher.hash("secret"))


async def test_app_provider_exposes_contracts(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Expose concrete implementations through their contracts."""
    provider = AppServiceProvider()
    repository = SqlUserRepository(session)
    service = build_user_service(session, dispatcher)

    assert provider.user_repository(repository) is repository
    assert isinstance(provider.user_repository(repository), UserRepository)
    assert provider.user_manager(service) is service
    assert isinstance(provider.user_manager(service), UserManager)


async def test_database_provider_builds_engine() -> None:
    """Build an async engine from the YAML configuration."""
    provider = DatabaseServiceProvider()

    engine = provider.engine(load_config())

    try:
        assert engine.url.drivername == "postgresql+psycopg"
    finally:
        await engine.dispose()


async def test_database_session_commits(engine: AsyncEngine) -> None:
    """Commit the session after a successful request."""
    provider = DatabaseServiceProvider()
    generator = provider.session(engine)
    session = await anext(generator)
    user = User(
        id=100,
        name="Ada",
        email="ada@example.com",
        password="hash",
    )
    session.add(user)

    with pytest.raises(StopAsyncIteration):
        await anext(generator)

    async with AsyncSession(engine) as check:
        assert await check.get(User, 100) is not None


async def test_database_session_rolls_back(engine: AsyncEngine) -> None:
    """Roll back the session when the request fails."""
    provider = DatabaseServiceProvider()
    generator = provider.session(engine)
    session = await anext(generator)
    session.add(
        User(
            id=101,
            name="Grace",
            email="grace@example.com",
            password="hash",
        ),
    )

    with pytest.raises(RuntimeError):
        await generator.athrow(RuntimeError("boom"))

    async with AsyncSession(engine) as check:
        assert await check.get(User, 101) is None


async def test_auth_provider_exposes_contracts(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Expose JWT and auth services through their contracts."""
    provider = AuthServiceProvider()
    config = load_config()
    jwt = JwtService(config)
    auth = build_auth_service(session, config, dispatcher)

    assert provider.token_service(jwt) is jwt
    assert isinstance(provider.token_service(jwt), TokenService)
    assert provider.authenticator(auth) is auth
    assert isinstance(provider.authenticator(auth), Authenticator)


def test_event_provider_returns_transports() -> None:
    """Provide the default mail, notification and broadcast transports."""
    provider = EventServiceProvider()

    assert isinstance(provider.mailer(), LogMailer)
    assert isinstance(provider.mailer(), Mailer)
    assert isinstance(provider.notifier(), LogNotifier)
    assert isinstance(provider.notifier(), Notifier)
    assert isinstance(provider.broadcaster(), LogBroadcaster)
    assert isinstance(provider.broadcaster(), Broadcaster)


async def test_event_provider_wires_listeners() -> None:
    """Dispatch events to the configured listeners."""
    provider = EventServiceProvider()
    mailer = RecordingMailer()
    notifier = RecordingNotifier()
    broadcaster = RecordingBroadcaster()
    dispatcher = provider.dispatcher(
        SendWelcomeEmail(mailer),
        SendAccountUpdatedEmail(mailer),
        SendAccountDeletedEmail(mailer),
        NotifyAccountChange(notifier),
        BroadcastUserEvent(broadcaster),
        LogUserEvent(),
    )

    assert isinstance(dispatcher, EventDispatcher)
    assert isinstance(dispatcher, SyncEventDispatcher)

    await dispatcher.dispatch(
        UserRegistered(user_id=1, name="Ada", email="ada@example.com"),
    )

    assert len(mailer.messages) == 1
    assert len(notifier.notifications) == 1
    assert len(broadcaster.broadcasts) == 1

    await dispatcher.dispatch(
        UserAuthenticated(user_id=1, email="ada@example.com"),
    )

    assert len(mailer.messages) == 1
    assert len(notifier.notifications) == 1
    assert len(broadcaster.broadcasts) == 1


async def test_container_resolves_contracts() -> None:
    """Resolve every contract through the application container."""
    container = create_container()
    try:
        async with container() as request_container:
            assert isinstance(
                await request_container.get(UserRepository),
                SqlUserRepository,
            )
            assert isinstance(
                await request_container.get(UserManager),
                UserService,
            )
            assert isinstance(
                await request_container.get(Authenticator),
                AuthService,
            )
            assert isinstance(
                await request_container.get(TokenService),
                JwtService,
            )
            assert isinstance(
                await request_container.get(EventDispatcher),
                SyncEventDispatcher,
            )
            assert isinstance(await request_container.get(Mailer), LogMailer)
            assert isinstance(
                await request_container.get(Notifier),
                LogNotifier,
            )
            assert isinstance(
                await request_container.get(Broadcaster),
                LogBroadcaster,
            )
    finally:
        await container.close()


def test_config_type_is_reusable() -> None:
    """Expose the configuration type used by providers."""
    assert isinstance(load_config(), Config)
