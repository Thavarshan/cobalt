"""Authentication result value object.

This module implements the authentication result value object.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cobalt.app.models.user import User


@dataclass(frozen=True)
class AuthResult:
    """A user paired with a freshly issued access token.

    Attributes:
        user: User record.
        token: Bearer token to verify.
        expires_in: Expires in.
    """

    user: User
    token: str
    expires_in: int
