"""Login user action."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.contracts.authenticator import (  # noqa: TC001 - Dishka reads it
    Authenticator,
)

if TYPE_CHECKING:
    from cobalt.app.auth.result import AuthResult
    from cobalt.app.http.requests.login_user import LoginUserRequest


class LoginUserAction:
    """Authenticate a user from validated request data."""

    def __init__(self, auth: Authenticator) -> None:
        """Store the authenticator."""
        self.auth: Authenticator = auth

    async def execute(self, request: LoginUserRequest) -> AuthResult:
        """Authenticate and return the user with an access token."""
        return await self.auth.login(
            email=request.email,
            password=request.password,
        )
