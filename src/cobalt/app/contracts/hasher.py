"""Password hasher contract."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class Hasher(Protocol):
    """Hash and verify passwords."""

    def hash(self, value: str) -> str:
        """Hash ``value``."""

    def verify(self, value: str, hashed: str) -> bool:
        """Verify ``value`` against ``hashed``."""
