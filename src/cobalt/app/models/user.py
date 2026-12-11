"""User model.

This module implements the user model.
"""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from cobalt.app.concerns import HasTimestamps
from cobalt.database import Base


class User(HasTimestamps, Base):
    """A registered user.

    Attributes:
        id: Mapped supplied by the caller.
        name: Name of the record.
        email: Email address.
        password: Password supplied by the caller.
        token_version: Mapped supplied by the caller.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))
    token_version: Mapped[int] = mapped_column(Integer, default=0)
