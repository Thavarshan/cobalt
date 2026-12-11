"""Login user action."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.authenticator import (  # noqa: TC001 - Dishka reads it
    Authenticator,
)

if TYPE_CHECKING:
    from cobalt.app.auth.result import AuthResult


class LoginUserAction:
    """Authenticate a user from credentials supplied by any delivery layer."""

    def __init__(self, auth: Authenticator) -> None:
        """Store the authenticator."""
        self.auth: Authenticator = auth

    async def execute(self, *, email: str, password: str) -> AuthResult:
        """Authenticate and return the user with an access token."""
        return await self.auth.login(email=email, password=password)
