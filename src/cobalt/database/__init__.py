"""Database layer.

This module implements the database layer.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase

if TYPE_CHECKING:
    from collections.abc import Mapping


class Base(DeclarativeBase):
    """Base class for every ORM model.

    This class is the base class for every ORM model.
    """


def build_database_url(connection: Mapping[str, Any]) -> str:
    """Build a SQLAlchemy URL from a connection configuration mapping.

    Args:
        connection: Database connection mapping.

    Returns:
        A SQLAlchemy URL from a connection configuration mapping.
    """
    return URL.create(
        drivername=str(connection["driver"]),
        username=str(connection["username"]),
        password=connection.get("password") or None,
        host=str(connection["host"]),
        port=int(connection["port"]),
        database=str(connection["database"]),
    ).render_as_string(hide_password=False)
