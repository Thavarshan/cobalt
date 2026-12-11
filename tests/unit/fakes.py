"""Shared test doubles and service builders."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

from cobalt.app.auth.jwt import JwtService
from cobalt.app.repositories.user import SqlUserRepository
from cobalt.app.services.auth import AuthService
from cobalt.app.services.user import UserService
from cobalt.app.support.hashing import BcryptHasher

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession

    from cobalt.app.events.event import Event
    from cobalt.app.jobs.job import Job
    from cobalt.app.mail.message import MailMessage
    from cobalt.app.notifications.notification import Notification
    from cobalt.config import Config


class RecordingDispatcher:
    """Capture dispatched domain events."""

    def __init__(self) -> None:
        """Start with no recorded events."""
        self.events: list[Event] = []

    async def dispatch(self, event: Event) -> None:
        """Record ``event``."""
        self.events.append(event)


class RecordingJobDispatcher:
    """Capture dispatched jobs."""

    def __init__(self) -> None:
        """Start with no recorded jobs."""
        self.jobs: list[tuple[Job, float]] = []

    async def dispatch(self, job: Job, *, delay: float = 0.0) -> UUID:
        """Record ``job`` and return a stable identifier."""
        self.jobs.append((job, delay))
        return uuid4()


class RecordingMailer:
    """Capture sent mail messages."""

    def __init__(self) -> None:
        """Start with no recorded messages."""
        self.messages: list[MailMessage] = []

    async def send(self, message: MailMessage) -> None:
        """Record ``message``."""
        self.messages.append(message)


class RecordingNotifier:
    """Capture delivered notifications."""

    def __init__(self) -> None:
        """Start with no recorded notifications."""
        self.notifications: list[Notification] = []

    async def notify(self, notification: Notification) -> None:
        """Record ``notification``."""
        self.notifications.append(notification)


class RecordingBroadcaster:
    """Capture broadcast events."""

    def __init__(self) -> None:
        """Start with no recorded broadcasts."""
        self.broadcasts: list[tuple[str, Event]] = []

    async def broadcast(self, channel: str, event: Event) -> None:
        """Record ``event`` on ``channel``."""
        self.broadcasts.append((channel, event))


def build_user_service(
    session: AsyncSession,
    events: RecordingDispatcher,
) -> UserService:
    """Build a user service backed by the test session."""
    return UserService(
        users=SqlUserRepository(session),
        hasher=BcryptHasher(),
        events=events,
    )


def build_auth_service(
    session: AsyncSession,
    config: Config,
    events: RecordingDispatcher,
) -> AuthService:
    """Build an auth service backed by the test session."""
    return AuthService(
        users=build_user_service(session, events),
        tokens=JwtService(config),
        events=events,
    )
