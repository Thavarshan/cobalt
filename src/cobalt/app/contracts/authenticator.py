"""Authentication contract.

This module implements the authentication contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from cobalt.app.auth.result import AuthResult
    from cobalt.app.models.user import User


@runtime_checkable
class Authenticator(Protocol):
    """Register, authenticate and resolve users.

    Implementations of this protocol provide these operations.
    """

    async def register(
        self,
        *,
        name: str,
        email: str,
        password: str,
    ) -> AuthResult:
        """Register a user and issue an access token.

        Args:
            name: Name of the record.
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            A user and issue an access token.
        """
        ...

    async def login(self, *, email: str, password: str) -> AuthResult:
        """Authenticate a user and issue an access token.

        Args:
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            A user and issue an access token.
        """
        ...

    async def user_from_token(self, token: str) -> User:
        """Resolve the user referenced by ``token``.

        Args:
            token: Bearer token to verify.

        Returns:
            The user referenced by ``token``.
        """
        ...

    async def logout(self, user: User) -> None:
        """End the session for ``user``.

        Args:
            user: User record.
        """
        ...
