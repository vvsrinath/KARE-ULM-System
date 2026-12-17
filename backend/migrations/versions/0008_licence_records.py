"""licence records for signed offline .ulic licences

Revision ID: 0008_licence_records
Revises: 0007_student_login
Create Date: 2026-12-18 00:00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008_licence_records"
down_revision: Union[str, Sequence[str], None] = "0007_student_login"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "licence_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("licence_id", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False, server_default="issue"),
        sa.Column("installation_id", sa.String(length=64), nullable=False),
        sa.Column("lab_id", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("max_computers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("features_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("supersedes_licence_id", sa.String(length=64), nullable=True),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("signature", sa.Text(), nullable=False),
        sa.Column("imported_by", sa.String(length=64), nullable=True),
        sa.Column("imported_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_licence_records_licence_id", "licence_records", ["licence_id"], unique=True)
    op.create_index("ix_licence_records_installation_id", "licence_records", ["installation_id"])
    op.create_index("ix_licence_records_lab_id", "licence_records", ["lab_id"])
    op.create_index("ix_licence_records_status", "licence_records", ["status"])
    op.create_index("ix_licence_records_expires_at", "licence_records", ["expires_at"])
    op.create_index("ix_licence_records_supersedes", "licence_records", ["supersedes_licence_id"])


def downgrade() -> None:
    op.drop_table("licence_records")
