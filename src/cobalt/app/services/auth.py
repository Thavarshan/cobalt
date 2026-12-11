"""Authentication service.

This module implements the authentication service.
"""

from __future__ import annotations

import json
from datetime import datetime

import structlog

from cobalt.app.auth.result import AuthResult
from cobalt.app.cache.keys import user_cache_key
from cobalt.app.concerns import DispatchesEvents
from cobalt.app.contracts.authenticator import Authenticator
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
from cobalt.app.events import UserAuthenticated, UserLoggedOut
from cobalt.app.exceptions import InvalidTokenError, UserNotFoundError
from cobalt.app.models.user import User

logger = structlog.get_logger(__name__)


class AuthService(DispatchesEvents, Authenticator):
    """Register and authenticate users, issuing JWT access tokens.

    Attributes:
        users: User repository.
        tokens: Token service supplied by the caller.
        events: Event dispatcher.
        cache: Cache holding user snapshots, when configured.
        user_ttl: Lifetime of a cached user snapshot in seconds.
    """

    def __init__(
        self,
        users: UserManager,
        tokens: TokenService,
        events: EventDispatcher,
        cache: Cache | None = None,
        user_ttl: int = 60,
    ) -> None:
        """Store the user manager, token issuer, dispatcher, cache.

        Args:
            users: User repository.
            tokens: Token service supplied by the caller.
            events: Event dispatcher.
            cache: Cache holding user snapshots, when configured.
            user_ttl: Lifetime of a cached user snapshot in seconds.
        """
        self.users: UserManager = users
        self.tokens: TokenService = tokens
        self.events: EventDispatcher = events
        self.cache: Cache | None = cache
        self.user_ttl = user_ttl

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
        cached = await self._cached_user(user_id)
        if cached is not None:
            if version != (cached.token_version or 0):
                raise InvalidTokenError
            return cached
        try:
            user = await self.users.get(user_id)
        except UserNotFoundError as exc:
            raise InvalidTokenError from exc
        if version != (user.token_version or 0):
            raise InvalidTokenError
        await self._store_user(user)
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

    async def _cached_user(self, user_id: int) -> User | None:
        """Return the cached snapshot of user ``user_id``, if any.

        Args:
            user_id: Identifier of the user.

        Returns:
            The cached snapshot, or ``None`` on a miss, expiry,
            malformed payload, or unavailable cache (fail open
            so authentication falls back to the repository).
        """
        if self.cache is None:
            return None
        try:
            raw = await self.cache.get(user_cache_key(user_id))
        except Exception as exc:
            logger.warning("user_cache_read_failed", exc_info=exc)
            return None
        if raw is None:
            return None
        try:
            data = json.loads(raw)
            user = User(
                id=int(data["id"]),
                name=str(data["name"]),
                email=str(data["email"]),
                password=str(data["password"]),
                token_version=int(data["token_version"]),
            )
        except (KeyError, TypeError, ValueError) as exc:
            logger.warning("user_cache_malformed", exc_info=exc)
            return None
        for field in ("created_at", "updated_at"):
            stamp = data.get(field)
            if isinstance(stamp, str):
                setattr(user, field, datetime.fromisoformat(stamp))
        return user

    async def _store_user(self, user: User) -> None:
        """Store a snapshot of ``user`` in the cache, if configured.

        Args:
            user: User whose snapshot should be cached.
        """
        if self.cache is None:
            return
        payload = {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "password": user.password,
            "token_version": user.token_version or 0,
            "created_at": user.created_at.isoformat(),
            "updated_at": user.updated_at.isoformat(),
        }
        try:
            await self.cache.set(
                user_cache_key(user.id),
                json.dumps(payload),
                ttl=self.user_ttl,
            )
        except Exception as exc:
            logger.warning("user_cache_write_failed", exc_info=exc)

    def _result(self, user: User) -> AuthResult:
        """Issue an access token for ``user``."""
        token, expires_in = self.tokens.encode(
            user.id,
            user.token_version or 0,
        )
        return AuthResult(user=user, token=token, expires_in=expires_in)
