"""Create the jobs table.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-11 00:00:00
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import sqlalchemy as sa
from alembic import op

if TYPE_CHECKING:
    from collections.abc import Sequence

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the ``jobs`` table.

    The ``jobs`` table is created.
    """
    op.create_table(
        "jobs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("queue", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column(
            "available_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "reserved_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column("reserved_by", sa.String(length=255), nullable=True),
        sa.Column("timeout", sa.Float(), nullable=True),
        sa.Column("backoff", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_jobs_queue", "jobs", ["queue"])
    op.create_index("ix_jobs_available_at", "jobs", ["available_at"])


def downgrade() -> None:
    """Drop the ``jobs`` table.

    The ``jobs`` table is dropped.
    """
    op.drop_index("ix_jobs_available_at", table_name="jobs")
    op.drop_index("ix_jobs_queue", table_name="jobs")
    op.drop_table("jobs")
