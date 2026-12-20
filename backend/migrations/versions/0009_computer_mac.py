"""computer mac_address for manual/IP/MAC registration and bulk import

Revision ID: 0009_computer_mac
Revises: 0008_licence_records
Create Date: 2026-12-20 00:00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0009_computer_mac"
down_revision: Union[str, Sequence[str], None] = "0008_licence_records"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("computers", sa.Column("mac_address", sa.String(length=17), nullable=True))
    op.create_index("ix_computers_mac_address", "computers", ["mac_address"])
    op.create_index("uq_computers_lab_mac", "computers", ["lab_id", "mac_address"], unique=True)


def downgrade() -> None:
    op.drop_index("uq_computers_lab_mac", table_name="computers")
    op.drop_index("ix_computers_mac_address", table_name="computers")
    op.drop_column("computers", "mac_address")
