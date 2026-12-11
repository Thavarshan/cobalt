"""JSON Web Token helpers.

This module implements the jSON Web Token helpers.
"""

# PyJWT overloads are partially unknown under strict mode.
# pyright: reportUnknownMemberType=false

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

import jwt

from cobalt.app.contracts.token_service import TokenService
from cobalt.app.exceptions import InvalidTokenError
from cobalt.config import Config  # noqa: TC001 - Dishka reads it

if TYPE_CHECKING:
    from collections.abc import Mapping


class JwtService(TokenService):
    """Issue and verify JSON Web Tokens using the configured guard.

    Attributes:
        config: Application configuration.
    """

    def __init__(self, config: Config) -> None:
        """Read the active JWT guard from ``config``.

        Args:
            config: Application configuration.
        """
        guard_name = config.get_str("auth.default", "api")
        guard: Mapping[str, Any] = config.section(f"auth.guards.{guard_name}")
        self.secret: str = str(
            guard.get("secret", "") or config.get("app.key", ""),
        )
        self.algorithm: str = str(guard.get("algorithm", "HS256"))
        self.ttl: int = int(guard.get("ttl", 3600))
        self.issuer: str = str(guard.get("issuer", "cobalt"))
        if not self.secret:
            message = (
                "The application key is not configured. "
                "Run `make key-generate` first."
            )
            raise RuntimeError(message)

    def encode(self, user_id: int, version: int = 0) -> tuple[str, int]:
        """Create a token for ``user_id`` and return it with its lifetime.

        Args:
            user_id: Identifier of the user.
            version: Schema or API version.

        Returns:
            A token for ``user_id`` and return it with its lifetime.
        """
        issued_at = datetime.now(UTC)
        expires_at = issued_at + timedelta(seconds=self.ttl)
        payload = {
            "sub": str(user_id),
            "ver": version,
            "iat": int(issued_at.timestamp()),
            "exp": int(expires_at.timestamp()),
            "iss": self.issuer,
        }
        token = jwt.encode(payload, self.secret, algorithm=self.algorithm)
        return token, self.ttl

    def decode(self, token: str) -> Mapping[str, Any]:
        """Decode ``token``, raising when it is invalid or expired.

        Args:
            token: Bearer token to verify.

        Returns:
            ``token``, raising when it is invalid or expired.
        """
        try:
            return jwt.decode(
                token,
                self.secret,
                algorithms=[self.algorithm],
                issuer=self.issuer,
            )
        except jwt.InvalidTokenError as exc:
            raise InvalidTokenError from exc
