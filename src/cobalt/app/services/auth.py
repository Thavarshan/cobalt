"""Authentication service.

This module implements the authentication service.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from cobalt.app.auth.result import AuthResult
from cobalt.app.concerns import DispatchesEvents
from cobalt.app.contracts.authenticator import Authenticator
from cobalt.app.contracts.event_dispatcher import (  # noqa: TC001 - Dishka reads it
    EventDispatcher,
)
from cobalt.app.contracts.token_service import (  # noqa: TC001 - Dishka reads it
    TokenService,
)
from cobalt.app.contracts.user_manager import (  # noqa: TC001 - Dishka reads it
    UserManager,
)
from cobalt.app.events import UserAuthenticated, UserLoggedOut
from cobalt.app.exceptions import InvalidTokenError, UserNotFoundError

if TYPE_CHECKING:
    from cobalt.app.models.user import User


class AuthService(DispatchesEvents, Authenticator):
    """Register and authenticate users, issuing JWT access tokens.

    Attributes:
        users: User repository.
        tokens: Token service supplied by the caller.
        events: Event dispatcher.
    """

    def __init__(
        self,
        users: UserManager,
        tokens: TokenService,
        events: EventDispatcher,
    ) -> None:
        """Store the user manager, token issuer and event dispatcher.

        Args:
            users: User repository.
            tokens: Token service supplied by the caller.
            events: Event dispatcher.
        """
        self.users: UserManager = users
        self.tokens: TokenService = tokens
        self.events: EventDispatcher = events

    async def register(
        self,
        *,
        name: str,
        email: str,
        password: str,
    ) -> AuthResult:
        """Register a new user and return an access token.

        Args:
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            A new user and return an access token.
        """
        user = await self.users.create(
            name=name,
            email=email,
            password=password,
        )
        return self._result(user)

    async def login(self, *, email: str, password: str) -> AuthResult:
        """Authenticate a user and return an access token.

        Args:
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            A user and return an access token.
        """
        user = await self.users.authenticate(email=email, password=password)
        await self.dispatch(
            UserAuthenticated(user_id=user.id, email=user.email),
        )
        return self._result(user)

    async def user_from_token(self, token: str) -> User:
        """Resolve the user referenced by ``token``.

        Args:
            token: Bearer token to verify.

        Returns:
            The user referenced by ``token``.
        """
        payload = self.tokens.decode(token)
        try:
            user_id = int(str(payload.get("sub")))
            version = int(str(payload.get("ver", 0)))
        except (TypeError, ValueError) as exc:
            raise InvalidTokenError from exc
        try:
            user = await self.users.get(user_id)
        except UserNotFoundError as exc:
            raise InvalidTokenError from exc
        if version != (user.token_version or 0):
            raise InvalidTokenError
        return user

    async def logout(self, user: User) -> None:
        """End the session for ``user``, revoking its tokens.

        Args:
            user: User record.
        """
        await self.users.revoke_tokens(user.id)
        await self.dispatch(
            UserLoggedOut(user_id=user.id, email=user.email),
        )

    def _result(self, user: User) -> AuthResult:
        """Issue an access token for ``user``."""
        token, expires_in = self.tokens.encode(
            user.id,
            user.token_version or 0,
        )
        return AuthResult(user=user, token=token, expires_in=expires_in)
