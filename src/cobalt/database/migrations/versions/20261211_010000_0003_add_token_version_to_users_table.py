"""Add token version to users.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-11 01:00:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the ``token_version`` column to ``users``.

    The ``token_version`` column to ``users`` is added.
    """
    op.add_column(
        "users",
        sa.Column(
            "token_version",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Drop the ``token_version`` column from ``users``.

    The ``token_version`` column from ``users`` is dropped.
    """
    op.drop_column("users", "token_version")
