"""Update user action."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.user_manager import (  # noqa: TC001 - Dishka reads it
    UserManager,
)

if TYPE_CHECKING:
    from cobalt.app.models.user import User


class UpdateUserAction:
    """Update a user from values supplied by any delivery layer."""

    def __init__(self, users: UserManager) -> None:
        """Store the user manager."""
        self.users: UserManager = users

    async def execute(
        self,
        user_id: int,
        *,
        name: str | None = None,
        email: str | None = None,
        password: str | None = None,
    ) -> User:
        """Update and return the user."""
        return await self.users.update(
            user_id,
            name=name,
            email=email,
            password=password,
        )
