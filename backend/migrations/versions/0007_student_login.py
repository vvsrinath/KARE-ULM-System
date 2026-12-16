"""student login: users.must_change_password for registration-number logins

Revision ID: 0007_student_login
Revises: 0006_semester_lifecycle
Create Date: 2026-12-17 00:00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_student_login"
down_revision: Union[str, Sequence[str], None] = "0006_semester_lifecycle"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )


def downgrade() -> None:
    op.drop_column("users", "must_change_password")
