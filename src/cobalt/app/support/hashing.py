"""Password hashing helpers."""

import bcrypt

from cobalt.app.contracts.hasher import Hasher


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Check a plaintext password against a stored hash."""
    return bcrypt.checkpw(password.encode(), hashed.encode())


class BcryptHasher(Hasher):
    """Bcrypt implementation of the hasher contract."""

    def hash(self, value: str) -> str:
        """Hash ``value`` with bcrypt."""
        return hash_password(value)

    def verify(self, value: str, hashed: str) -> bool:
        """Verify ``value`` against ``hashed``."""
        return verify_password(value, hashed)
