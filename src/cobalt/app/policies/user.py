"""User authorization policy."""

from cobalt.app.models.user import User


class UserPolicy:
    """Determine which user records an authenticated user may access."""

    def view(self, user: User, record: User) -> bool:
        """Allow viewing only one's own record."""
        return self._owns(user, record)

    def update(self, user: User, record: User) -> bool:
        """Allow updating only one's own record."""
        return self._owns(user, record)

    def delete(self, user: User, record: User) -> bool:
        """Allow deleting only one's own record."""
        return self._owns(user, record)

    @staticmethod
    def _owns(user: User, record: User) -> bool:
        """Return whether ``record`` belongs to ``user``."""
        return user.id == record.id
