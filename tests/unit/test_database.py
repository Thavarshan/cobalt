"""Tests for database URL construction."""

from cobalt.database import build_database_url


def test_build_database_url_with_password() -> None:
    """Include credentials when a password is configured."""
    url = build_database_url(
        {
            "driver": "postgresql+psycopg",
            "username": "cobalt",
            "password": "secret",
            "host": "localhost",
            "port": 5432,
            "database": "cobalt",
        },
    )

    assert url == "postgresql+psycopg://cobalt:secret@localhost:5432/cobalt"


def test_build_database_url_without_password() -> None:
    """Omit the password separator when no password is configured."""
    url = build_database_url(
        {
            "driver": "postgresql+psycopg",
            "username": "cobalt",
            "host": "localhost",
            "port": 5432,
            "database": "cobalt",
        },
    )

    assert url == "postgresql+psycopg://cobalt@localhost:5432/cobalt"
