"""Update user action."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.user_manager import (  # noqa: TC001 - Dishka reads it
    UserManager,
)

if TYPE_CHECKING:
    from cobalt.app.http.requests.update_user import UpdateUserRequest
    from cobalt.app.models.user import User


class UpdateUserAction:
    """Update a user from validated request data."""

    def __init__(self, users: UserManager) -> None:
        """Store the user manager."""
        self.users: UserManager = users

    async def execute(
        self,
        user_id: int,
        request: UpdateUserRequest,
    ) -> User:
        """Update and return the user."""
        return await self.users.update(
            user_id,
            name=request.name,
            email=request.email,
            password=request.password,
        )
