"""Authentication service provider."""

from __future__ import annotations

from typing import Any

from dishka import Provider, Scope, provide
from fastapi import Request  # noqa: TC002 - Dishka reads it

from cobalt.app.auth.guards import token_from_request
from cobalt.app.auth.jwt import JwtService
from cobalt.app.contracts.authenticator import (  # noqa: TC001 - Dishka reads it
    Authenticator,
)
from cobalt.app.contracts.token_service import (  # noqa: TC001 - Dishka reads it
    TokenService,
)
from cobalt.app.models.user import User
from cobalt.app.services.auth import AuthService


class AuthServiceProvider(Provider):
    """Binds JWT issuance and request authentication."""

    jwt = provide(JwtService, scope=Scope.APP)

    @provide(scope=Scope.APP)
    def token_service(self, jwt: JwtService) -> TokenService:
        """Expose JWT handling through its contract."""
        return jwt

    auth_service = provide(AuthService, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def authenticator(self, auth: AuthService) -> Authenticator:
        """Expose the auth service through its contract."""
        return auth

    @provide(scope=Scope.REQUEST)
    async def current_user(
        self,
        request: Request,
        auth: Authenticator,
    ) -> User:
        """Return the user authenticated by the request token."""
        cached: Any = getattr(request.state, "user", None)
        if isinstance(cached, User):
            return cached
        user = await auth.user_from_token(token_from_request(request))
        request.state.user = user
        return user
