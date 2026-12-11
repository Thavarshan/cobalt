"""Password hashing helpers.

This module implements the password hashing helpers.
"""

import bcrypt

from cobalt.app.contracts.hasher import Hasher


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt.

    Args:
        password: Password supplied by the caller.

    Returns:
        A plaintext password with bcrypt.
    """
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Check a plaintext password against a stored hash.

    Args:
        password: Password supplied by the caller.
        hashed: Hashed password value.

    Returns:
        A plaintext password against a stored hash.
    """
    return bcrypt.checkpw(password.encode(), hashed.encode())


class BcryptHasher(Hasher):
    """Bcrypt implementation of the hasher contract.

    This class is the bcrypt implementation of the hasher contract.
    """

    def hash(self, value: str) -> str:
        """Hash ``value`` with bcrypt.

        Args:
            value: Value to process.

        Returns:
            ``value`` with bcrypt.
        """
        return hash_password(value)

    def verify(self, value: str, hashed: str) -> bool:
        """Verify ``value`` against ``hashed``.

        Args:
            value: Value to process.
            hashed: Hashed password value.

        Returns:
            ``value`` against ``hashed``.
        """
        return verify_password(value, hashed)
