"""Create the rate_limits table.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-11 01:03:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the ``rate_limits`` table.

    The ``rate_limits`` table is created.
    """
    op.create_table(
        "rate_limits",
        sa.Column("key", sa.String(length=255), primary_key=True),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column(
            "window_started_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Drop the ``rate_limits`` table.

    The ``rate_limits`` table is dropped.
    """
    op.drop_table("rate_limits")
