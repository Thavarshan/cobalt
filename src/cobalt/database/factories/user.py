"""User factory."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from cobalt.app.contracts.factory import Factory
from cobalt.app.models.user import User
from cobalt.app.support.hashing import hash_password


class UserFactory(Factory[User]):
    """Build user model instances."""

    model = User

    def definition(self) -> dict[str, Any]:
        """Return default attributes for a user."""
        return {
            "name": self.faker.name(),
            "email": f"{uuid4().hex}@example.com",
            "password": hash_password("password"),
        }
