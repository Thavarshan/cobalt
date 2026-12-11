"""Authentication result value object."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cobalt.app.models.user import User


@dataclass(frozen=True)
class AuthResult:
    """A user paired with a freshly issued access token."""

    user: User
    token: str
    expires_in: int
