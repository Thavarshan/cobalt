"""Authentication service provider.

This module implements the authentication service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from __future__ import annotations

from dishka import Provider, Scope, provide
from fastapi import Request  # noqa: TC002 - Dishka reads it

from cobalt.app.auth.guards import resolve_user
from cobalt.app.auth.jwt import JwtService
from cobalt.app.contracts.authenticator import (  # noqa: TC001 - Dishka reads it
    Authenticator,
)
from cobalt.app.contracts.cache import Cache  # noqa: TC001 - Dishka reads it
from cobalt.app.contracts.event_dispatcher import (  # noqa: TC001 - Dishka reads it
    EventDispatcher,
)
from cobalt.app.contracts.token_service import (  # noqa: TC001 - Dishka reads it
    TokenService,
)
from cobalt.app.contracts.user_manager import (  # noqa: TC001 - Dishka reads it
    UserManager,
)
from cobalt.app.models.user import User  # noqa: TC001 - Dishka reads it
from cobalt.app.services.auth import AuthService
from cobalt.config import Config  # noqa: TC001 - Dishka reads it


class AuthServiceProvider(Provider):
    """Bind JWT issuance and request authentication.

    The JWT issuance and request authentication is bound.
    """

    jwt = provide(JwtService, scope=Scope.APP)

    @provide(scope=Scope.APP)
    def token_service(self, jwt_service: JwtService) -> TokenService:
        """Expose JWT handling through its contract.

        Args:
            jwt_service: Jwt service supplied by the caller.

        Returns:
            JWT handling through its contract.
        """
        return jwt_service

    @provide(scope=Scope.REQUEST)
    def auth_service(
        self,
        users: UserManager,
        tokens: TokenService,
        events: EventDispatcher,
        cache: Cache,
        config: Config,
    ) -> AuthService:
        """Build the auth service with the shared cache.

        Args:
            users: User manager service.
            tokens: Token service supplied by the caller.
            events: Event dispatcher.
            cache: Cache holding user snapshots.
            config: Application configuration.

        Returns:
            The auth service bound to the shared cache.
        """
        return AuthService(
            users,
            tokens,
            events,
            cache=cache,
            user_ttl=config.get_int("cache.user_ttl", 60),
        )

    @provide(scope=Scope.REQUEST)
    def authenticator(self, auth: AuthService) -> Authenticator:
        """Expose the auth service through its contract.

        Args:
            auth: Authentication configuration.

        Returns:
            The auth service through its contract.
        """
        return auth

    @provide(scope=Scope.REQUEST)
    async def current_user(
        self,
        request: Request,
        auth: Authenticator,
    ) -> User:
        """Return the user authenticated by the request token.

        Args:
            request: Incoming HTTP request.
            auth: Authentication configuration.

        Returns:
            The user authenticated by the request token.
        """
        return await resolve_user(request, auth)
