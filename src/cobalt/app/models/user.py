"""User model."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from cobalt.app.concerns import HasTimestamps, Notifiable
from cobalt.database import Base


class User(HasTimestamps, Notifiable, Base):
    """A registered user."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))

    @property
    def notification_email(self) -> str:
        """Return the user's notification address."""
        return self.email
