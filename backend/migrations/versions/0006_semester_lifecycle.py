"""semester lifecycle: semester_cycles table for 6-month builds

Revision ID: 0006_semester_lifecycle
Revises: 0005_foundation_phase1
Create Date: 2026-12-17 00:00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_semester_lifecycle"
down_revision: Union[str, Sequence[str], None] = "0005_foundation_phase1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "semester_cycles",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("cycle_id", sa.String(length=64), nullable=False),
        sa.Column("installation_id", sa.String(length=64), nullable=False),
        sa.Column("build_id", sa.String(length=64), nullable=False),
        sa.Column("product_version", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archive_path", sa.Text(), nullable=True),
        sa.Column("previous_cycle_id", sa.String(length=64), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_semester_cycles_cycle_id", "semester_cycles", ["cycle_id"], unique=True)
    op.create_index("ix_semester_cycles_installation_id", "semester_cycles", ["installation_id"])
    op.create_index("ix_semester_cycles_build_id", "semester_cycles", ["build_id"])
    op.create_index("ix_semester_cycles_status", "semester_cycles", ["status"])
    op.create_index("ix_semester_cycles_expires_at", "semester_cycles", ["expires_at"])
    op.create_index("ix_semester_cycles_previous_cycle_id", "semester_cycles", ["previous_cycle_id"])


def downgrade() -> None:
    op.drop_table("semester_cycles")
