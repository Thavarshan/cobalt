"""Shared test doubles and service builders."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from cobalt.app.auth.jwt import JwtService
from cobalt.app.contracts.broadcaster import Broadcaster
from cobalt.app.contracts.event_dispatcher import EventDispatcher
from cobalt.app.contracts.job_dispatcher import JobDispatcher
from cobalt.app.contracts.mailer import Mailer
from cobalt.app.contracts.notifier import Notifier
from cobalt.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from cobalt.app.models.user import User
from cobalt.app.repositories.user import SqlUserRepository
from cobalt.app.services.auth import AuthService
from cobalt.app.services.user import UserService
from cobalt.app.support.hashing import BcryptHasher

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession

    from cobalt.app.contracts.cache import Cache
    from cobalt.app.events.event import Event
    from cobalt.app.jobs.job import Job
    from cobalt.app.mail.message import MailMessage
    from cobalt.app.models.workflow_run import WorkflowRunRecord
    from cobalt.app.notifications.notification import Notification
    from cobalt.config import Config


class RecordingDispatcher(EventDispatcher):
    """Capture dispatched domain events."""

    def __init__(self) -> None:
        """Start with no recorded events."""
        self.events: list[Event] = []

    async def dispatch(self, event: Event) -> None:
        """Record ``event``."""
        self.events.append(event)


class RecordingJobDispatcher(JobDispatcher):
    """Capture dispatched jobs."""

    def __init__(self) -> None:
        """Start with no recorded jobs."""
        self.jobs: list[tuple[Job, float]] = []

    async def dispatch(self, job: Job, *, delay: float = 0.0) -> UUID:
        """Record ``job`` and return a stable identifier."""
        self.jobs.append((job, delay))
        return uuid4()


class RecordingMailer(Mailer):
    """Capture sent mail messages."""

    def __init__(self) -> None:
        """Start with no recorded messages."""
        self.messages: list[MailMessage] = []

    async def send(self, message: MailMessage) -> None:
        """Record ``message``."""
        self.messages.append(message)


class RecordingNotifier(Notifier):
    """Capture delivered notifications."""

    def __init__(self) -> None:
        """Start with no recorded notifications."""
        self.notifications: list[Notification] = []

    async def notify(self, notification: Notification) -> None:
        """Record ``notification``."""
        self.notifications.append(notification)


class RecordingBroadcaster(Broadcaster):
    """Capture broadcast events."""

    def __init__(self) -> None:
        """Start with no recorded broadcasts."""
        self.broadcasts: list[tuple[str, Event]] = []

    async def broadcast(self, channel: str, event: Event) -> None:
        """Record ``event`` on ``channel``."""
        self.broadcasts.append((channel, event))


def build_user(
    user_id: int = 1,
    email: str = "ada@example.com",
    **overrides: Any,
) -> User:
    """Build an unsaved user with sensible defaults."""
    attributes: dict[str, Any] = {
        "id": user_id,
        "name": "Ada",
        "email": email,
        "password": "hash",
        "created_at": datetime.now(UTC),
    }
    attributes.update(overrides)
    return User(**attributes)


class StubWorkflowRunRepository(WorkflowRunRepository):
    """Workflow run repository stub recording added records."""

    def __init__(self, record: WorkflowRunRecord | None = None) -> None:
        """Store the record ``find`` should return."""
        self.record = record
        self.records: list[WorkflowRunRecord] = []

    async def find(self, identifier: UUID) -> WorkflowRunRecord | None:
        """Return the preset record."""
        return self.record

    async def add(self, instance: WorkflowRunRecord) -> WorkflowRunRecord:
        """Record and return ``instance``."""
        self.records.append(instance)
        return instance

    async def save(self, instance: WorkflowRunRecord) -> WorkflowRunRecord:
        """Return ``instance`` unchanged."""
        return instance


def build_user_service(
    session: AsyncSession,
    events: RecordingDispatcher,
    cache: Cache | None = None,
) -> UserService:
    """Build a user service backed by the test session."""
    return UserService(
        users=SqlUserRepository(session),
        hasher=BcryptHasher(),
        events=events,
        cache=cache,
    )


def build_auth_service(
    session: AsyncSession,
    config: Config,
    events: RecordingDispatcher,
    cache: Cache | None = None,
) -> AuthService:
    """Build an auth service backed by the test session."""
    return AuthService(
        users=build_user_service(session, events, cache=cache),
        tokens=JwtService(config),
        events=events,
        cache=cache,
    )
