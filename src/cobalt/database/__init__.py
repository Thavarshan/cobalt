"""Database layer."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy.orm import DeclarativeBase

if TYPE_CHECKING:
    from collections.abc import Mapping


class Base(DeclarativeBase):
    """Base class for every ORM model."""


def build_database_url(connection: Mapping[str, Any]) -> str:
    """Build a SQLAlchemy URL from a connection configuration mapping."""
    driver = connection["driver"]
    username = connection["username"]
    password = connection.get("password")
    credentials = f"{username}:{password}" if password else username
    host = connection["host"]
    port = connection["port"]
    database = connection["database"]
    return f"{driver}://{credentials}@{host}:{port}/{database}"
