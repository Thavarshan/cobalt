"""User service.

This module implements the user service.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from cobalt.app.cache.keys import user_cache_key
from cobalt.app.concerns import DispatchesEvents
from cobalt.app.contracts.cache import Cache  # noqa: TC001 - Dishka reads it
from cobalt.app.contracts.event_dispatcher import (  # noqa: TC001 - Dishka reads it
    EventDispatcher,
)
from cobalt.app.contracts.hasher import Hasher  # noqa: TC001 - Dishka reads it
from cobalt.app.contracts.user_manager import UserManager
from cobalt.app.contracts.user_repository import (  # noqa: TC001 - Dishka reads it
    UserRepository,
)
from cobalt.app.events import UserDeleted, UserRegistered, UserUpdated
from cobalt.app.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    UserNotFoundError,
)
from cobalt.app.models.user import User
from cobalt.app.support.lookup import require_found
from cobalt.app.support.transactions import translating_integrity_errors

logger = structlog.get_logger(__name__)

if TYPE_CHECKING:
    from collections.abc import Sequence


class UserService(DispatchesEvents, UserManager):
    """Business logic for managing users.

    Attributes:
        users: User repository.
        hasher: Password hasher.
        events: Event dispatcher.
        cache: Cache holding user snapshots, when configured.
    """

    def __init__(
        self,
        users: UserRepository,
        hasher: Hasher,
        events: EventDispatcher,
        cache: Cache | None = None,
    ) -> None:
        """Store the repository, hasher, dispatcher and cache.

        Args:
            users: User repository.
            hasher: Password hasher.
            events: Event dispatcher.
            cache: Cache holding user snapshots, when configured.
        """
        self.users: UserRepository = users
        self.hasher: Hasher = hasher
        self.events: EventDispatcher = events
        self.cache: Cache | None = cache

    async def list(self) -> Sequence[User]:
        """Return every user.

        Returns:
            Every user.
        """
        return await self.users.all()

    async def first(self) -> User:
        """Return the first user, raising when none exist.

        Returns:
            The first user, raising when none exist.
        """
        return require_found(
            await self.users.first(),
            UserNotFoundError,
        )

    async def get(self, user_id: int) -> User:
        """Return the user with ``user_id``.

        Args:
            user_id: Identifier of the user.

        Returns:
            The user with ``user_id``.
        """
        return require_found(
            await self.users.find(user_id),
            lambda: UserNotFoundError(user_id),
        )

    async def authenticate(self, *, email: str, password: str) -> User:
        """Return the user matching ``email`` and ``password``.

        Args:
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            The user matching ``email`` and ``password``.
        """
        user = await self.users.find_by_email(email)
        if user is None or not self.hasher.verify(password, user.password):
            raise InvalidCredentialsError
        return user

    async def create(self, *, name: str, email: str, password: str) -> User:
        """Create a new user after checking the email is free.

        Args:
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            A new user after checking the email is free.
        """
        if await self.users.email_exists(email):
            raise EmailAlreadyRegisteredError(email)
        user = User(
            name=name,
            email=email,
            password=self.hasher.hash(password),
        )
        user = await self._persist(user)
        await self.dispatch(
            UserRegistered(
                user_id=user.id,
                name=user.name,
                email=user.email,
            ),
        )
        return user

    async def update(
        self,
        user_id: int,
        *,
        name: str | None = None,
        email: str | None = None,
        password: str | None = None,
    ) -> User:
        """Update the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            The user with ``user_id``.
        """
        user = await self.get(user_id)
        if email is not None and email != user.email:
            if await self.users.email_exists(email):
                raise EmailAlreadyRegisteredError(email)
            user.email = email
        if name is not None:
            user.name = name
        if password is not None:
            user.password = self.hasher.hash(password)
            user.token_version = (user.token_version or 0) + 1
        user = await self._persist(user)
        await self._invalidate(user.id)
        await self.dispatch(
            UserUpdated(
                user_id=user.id,
                name=user.name,
                email=user.email,
            ),
        )
        return user

    async def revoke_tokens(self, user_id: int) -> None:
        """Invalidate every outstanding token for the user.

        Args:
            user_id: Identifier of the user.
        """
        user = await self.get(user_id)
        user.token_version = (user.token_version or 0) + 1
        await self.users.save(user)
        await self._invalidate(user.id)

    async def delete(self, user_id: int) -> None:
        """Delete the user with ``user_id``.

        Args:
            user_id: Identifier of the user.
        """
        user = await self.get(user_id)
        user_id_value = user.id
        name = user.name
        email = user.email
        await self.users.delete(user)
        await self._invalidate(user_id_value)
        await self.dispatch(
            UserDeleted(
                user_id=user_id_value,
                name=name,
                email=email,
            ),
        )

    async def _invalidate(self, user_id: int) -> None:
        """Evict the cached snapshot of the user with ``user_id``.

        Failures are logged and swallowed: the snapshot expires
        on its own TTL, so a broken cache must not fail mutations.

        Args:
            user_id: Identifier of the user to evict.
        """
        if self.cache is None:
            return
        try:
            await self.cache.delete(user_cache_key(user_id))
        except Exception as exc:
            logger.warning(
                "cache_invalidation_failed",
                user_id=user_id,
                exc_info=exc,
            )

    async def _persist(self, user: User) -> User:
        """Save ``user``, mapping a lost duplicate-email race to a 422."""
        async with translating_integrity_errors(
            lambda: EmailAlreadyRegisteredError(user.email),
        ):
            return await self.users.save(user)
