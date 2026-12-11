"""Token service contract.

This module implements the token service contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping


@runtime_checkable
class TokenService(Protocol):
    """Encode and decode access tokens.

    Implementations of this protocol provide these operations.
    """

    def encode(self, user_id: int, version: int = 0) -> tuple[str, int]:
        """Return an access token and its lifetime in seconds.

        ``version`` must match the user's current token version for the
        token to be accepted later.
        """
        ...

    def decode(self, token: str) -> Mapping[str, Any]:
        """Return the token claims, raising when invalid.

        Args:
            token: Bearer token to verify.

        Returns:
            The token claims, raising when invalid.
        """
        ...
