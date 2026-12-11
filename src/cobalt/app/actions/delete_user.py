"""Delete user action."""

from __future__ import annotations

from cobalt.app.contracts.user_manager import (  # noqa: TC001 - Dishka reads it
    UserManager,
)


class DeleteUserAction:
    """Delete a user by identifier."""

    def __init__(self, users: UserManager) -> None:
        """Store the user manager."""
        self.users: UserManager = users

    async def execute(self, user_id: int) -> None:
        """Delete the user with ``user_id``."""
        await self.users.delete(user_id)
