"""Tests for password hashing."""

from cobalt.app.support.hashing import hash_password, verify_password


def test_hash_and_verify_password() -> None:
    """Hash a password and verify only the matching plaintext."""
    hashed = hash_password("password123")

    assert hashed != "password123"
    assert verify_password("password123", hashed)
    assert not verify_password("wrong-password", hashed)
