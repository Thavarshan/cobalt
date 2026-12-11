"""Password hasher contract.

This module implements the password hasher contract.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class Hasher(Protocol):
    """Hash and verify passwords.

    Implementations of this protocol provide these operations.
    """

    def hash(self, value: str) -> str:
        """Hash ``value``.

        Args:
            value: Value to process.

        Returns:
            ``value``.
        """
        ...

    def verify(self, value: str, hashed: str) -> bool:
        """Verify ``value`` against ``hashed``.

        Args:
            value: Value to process.
            hashed: Hashed password value.

        Returns:
            ``value`` against ``hashed``.
        """
        ...
