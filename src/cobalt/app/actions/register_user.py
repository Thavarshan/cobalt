"""Register user action."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.authenticator import (  # noqa: TC001 - Dishka reads it
    Authenticator,
)

if TYPE_CHECKING:
    from cobalt.app.auth.result import AuthResult


class RegisterUserAction:
    """Register a user from values supplied by any delivery layer."""

    def __init__(self, auth: Authenticator) -> None:
        """Store the authenticator."""
        self.auth: Authenticator = auth

    async def execute(
        self,
        *,
        name: str,
        email: str,
        password: str,
    ) -> AuthResult:
        """Register and return the new user with an access token."""
        return await self.auth.register(
            name=name,
            email=email,
            password=password,
        )
