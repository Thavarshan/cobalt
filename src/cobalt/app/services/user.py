"""User service."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy.exc import IntegrityError

from cobalt.app.concerns import DispatchesEvents
from cobalt.app.contracts.event_dispatcher import (  # noqa: TC001 - Dishka reads it
    EventDispatcher,
)
from cobalt.app.contracts.hasher import Hasher  # noqa: TC001 - Dishka reads it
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

if TYPE_CHECKING:
    from collections.abc import Sequence


class UserService(DispatchesEvents):
    """Business logic for managing users."""

    def __init__(
        self,
        users: UserRepository,
        hasher: Hasher,
        events: EventDispatcher,
    ) -> None:
        """Store the repository, hasher and event dispatcher."""
        self.users: UserRepository = users
        self.hasher: Hasher = hasher
        self.events: EventDispatcher = events

    async def list(self) -> Sequence[User]:
        """Return every user."""
        return await self.users.all()

    async def first(self) -> User:
        """Return the first user, raising when none exist."""
        user = await self.users.first()
        return self._require(user)

    async def get(self, user_id: int) -> User:
        """Return the user with ``user_id``."""
        return self._require(await self.users.find(user_id), user_id)

    async def authenticate(self, *, email: str, password: str) -> User:
        """Return the user matching ``email`` and ``password``."""
        user = await self.users.find_by_email(email)
        if user is None or not self.hasher.verify(password, user.password):
            raise InvalidCredentialsError
        return user

    async def create(self, *, name: str, email: str, password: str) -> User:
        """Create a new user after checking the email is free."""
        if await self.users.email_exists(email):
            raise EmailAlreadyRegisteredError(email)
        user = User(
            name=name,
            email=email,
            password=self.hasher.hash(password),
        )
        async with self.users.transaction():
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
        """Update the user with ``user_id``."""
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
        async with self.users.transaction():
            user = await self._persist(user)
            await self.dispatch(
                UserUpdated(
                    user_id=user.id,
                    name=user.name,
                    email=user.email,
                ),
            )
        return user

    async def revoke_tokens(self, user_id: int) -> None:
        """Invalidate every outstanding token for the user."""
        user = await self.get(user_id)
        user.token_version = (user.token_version or 0) + 1
        await self.users.save(user)

    async def delete(self, user_id: int) -> None:
        """Delete the user with ``user_id``."""
        user = await self.get(user_id)
        user_id_value = user.id
        name = user.name
        email = user.email
        async with self.users.transaction():
            await self.users.delete(user)
            await self.dispatch(
                UserDeleted(
                    user_id=user_id_value,
                    name=name,
                    email=email,
                ),
            )

    async def _persist(self, user: User) -> User:
        """Save ``user``, mapping a lost duplicate-email race to a 422."""
        try:
            return await self.users.save(user)
        except IntegrityError as exc:
            raise EmailAlreadyRegisteredError(user.email) from exc

    @staticmethod
    def _require(user: User | None, user_id: int | None = None) -> User:
        if user is None:
            raise UserNotFoundError(user_id)
        return user
