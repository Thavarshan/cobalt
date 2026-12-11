"""Register user action."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.authenticator import (  # noqa: TC001 - Dishka reads it
    Authenticator,
)

if TYPE_CHECKING:
    from cobalt.app.auth.result import AuthResult
    from cobalt.app.http.requests.store_user import StoreUserRequest


class RegisterUserAction:
    """Register a user from validated request data."""

    def __init__(self, auth: Authenticator) -> None:
        """Store the authenticator."""
        self.auth: Authenticator = auth

    async def execute(self, request: StoreUserRequest) -> AuthResult:
        """Register and return the new user with an access token."""
        return await self.auth.register(
            name=request.name,
            email=request.email,
            password=request.password,
        )
