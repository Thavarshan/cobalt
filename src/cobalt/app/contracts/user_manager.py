"""User manager contract."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from cobalt.app.models.user import User


@runtime_checkable
class UserManager(Protocol):
    """Application operations for managing users."""

    async def list(self) -> Sequence[User]:
        """Return every user."""

    async def first(self) -> User:
        """Return the first user, raising when none exist."""

    async def get(self, user_id: int) -> User:
        """Return the user with ``user_id``."""

    async def authenticate(self, *, email: str, password: str) -> User:
        """Return the user matching ``email`` and ``password``."""

    async def create(self, *, name: str, email: str, password: str) -> User:
        """Create and return a user."""

    async def update(
        self,
        user_id: int,
        *,
        name: str | None = None,
        email: str | None = None,
        password: str | None = None,
    ) -> User:
        """Update and return a user."""

    async def delete(self, user_id: int) -> None:
        """Delete the user with ``user_id``."""

    async def revoke_tokens(self, user_id: int) -> None:
        """Invalidate every outstanding token for the user."""
