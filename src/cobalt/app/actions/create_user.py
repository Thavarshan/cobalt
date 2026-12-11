"""Create user action."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.user_manager import (  # noqa: TC001 - Dishka reads it
    UserManager,
)

if TYPE_CHECKING:
    from cobalt.app.http.requests.store_user import StoreUserRequest
    from cobalt.app.models.user import User


class CreateUserAction:
    """Create a user from validated request data."""

    def __init__(self, users: UserManager) -> None:
        """Store the user manager."""
        self.users: UserManager = users

    async def execute(self, request: StoreUserRequest) -> User:
        """Create and return the new user."""
        return await self.users.create(
            name=request.name,
            email=request.email,
            password=request.password,
        )
