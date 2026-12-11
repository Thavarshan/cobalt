"""Tests for database URL construction."""

from sqlalchemy.engine import make_url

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


def test_build_database_url_preserves_special_characters() -> None:
    """Round-trip credentials that contain URL-reserved characters."""
    url = build_database_url(
        {
            "driver": "postgresql+psycopg",
            "username": "user@example.com",
            "password": "p@ss word",
            "host": "localhost",
            "port": "5432",
            "database": "cobalt",
        },
    )

    parsed = make_url(url)
    assert parsed.username == "user@example.com"
    assert parsed.password == "p@ss word"
    assert parsed.port == 5432
