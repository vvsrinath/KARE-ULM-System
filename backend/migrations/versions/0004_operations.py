"""operations: sessions, allocation, attendance, exams, maintenance, backups

Revision ID: 0004_operations
Revises: 0003_academic_students
Create Date: 2026-12-16 03:00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_operations"
down_revision: Union[str, Sequence[str], None] = "0003_academic_students"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "computers",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("lab_id", sa.String(length=64), sa.ForeignKey("labs.lab_id"), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("hostname", sa.String(length=255), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'available'")),
        sa.Column("specs", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
        sa.UniqueConstraint("lab_id", "name", name="uq_computers_lab_name"),
    )
    op.create_index("ix_computers_lab_id", "computers", ["lab_id"])
    op.create_index("ix_computers_status", "computers", ["status"])

    op.create_table(
        "practical_sessions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("lab_id", sa.String(length=64), sa.ForeignKey("labs.lab_id"), nullable=False),
        sa.Column("practical_id", sa.Integer(), nullable=True),
        sa.Column("faculty_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'scheduled'")),
        sa.Column("exam_mode", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_practical_sessions_lab_id", "practical_sessions", ["lab_id"])
    op.create_index("ix_practical_sessions_practical_id", "practical_sessions", ["practical_id"])
    op.create_index("ix_practical_sessions_faculty_id", "practical_sessions", ["faculty_id"])
    op.create_index("ix_practical_sessions_status", "practical_sessions", ["status"])
    op.create_index("ix_practical_sessions_exam_mode", "practical_sessions", ["exam_mode"])

    op.create_table(
        "session_students",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("practical_sessions.id"), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'enrolled'")),
        *_timestamps(),
        sa.UniqueConstraint("session_id", "student_id", name="uq_session_student"),
    )
    op.create_index("ix_session_students_session_id", "session_students", ["session_id"])
    op.create_index("ix_session_students_student_id", "session_students", ["student_id"])

    op.create_table(
        "allocations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("practical_sessions.id"), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("computer_id", sa.Integer(), sa.ForeignKey("computers.id"), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'active'")),
        sa.Column("allocated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_allocations_session_id", "allocations", ["session_id"])
    op.create_index("ix_allocations_student_id", "allocations", ["student_id"])
    op.create_index("ix_allocations_computer_id", "allocations", ["computer_id"])
    op.create_index("ix_allocations_status", "allocations", ["status"])

    op.create_table(
        "attendance_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("practical_sessions.id"), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("computer_id", sa.Integer(), sa.ForeignKey("computers.id"), nullable=True),
        sa.Column("device_id", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'present'")),
        sa.Column("source", sa.String(length=50), nullable=False, server_default=sa.text("'manual'")),
        sa.Column("marked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_attendance_events_session_id", "attendance_events", ["session_id"])
    op.create_index("ix_attendance_events_student_id", "attendance_events", ["student_id"])
    op.create_index("ix_attendance_events_computer_id", "attendance_events", ["computer_id"])
    op.create_index("ix_attendance_events_device_id", "attendance_events", ["device_id"])

    op.create_table(
        "exam_sessions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("lab_id", sa.String(length=64), sa.ForeignKey("labs.lab_id"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("course_code", sa.String(length=100), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'scheduled'")),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_exam_sessions_lab_id", "exam_sessions", ["lab_id"])
    op.create_index("ix_exam_sessions_status", "exam_sessions", ["status"])

    op.create_table(
        "exam_rosters",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("exam_session_id", sa.Integer(), sa.ForeignKey("exam_sessions.id"), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("seat_label", sa.String(length=50), nullable=True),
        *_timestamps(),
        sa.UniqueConstraint("exam_session_id", "student_id", name="uq_exam_roster_student"),
    )
    op.create_index("ix_exam_rosters_exam_session_id", "exam_rosters", ["exam_session_id"])
    op.create_index("ix_exam_rosters_student_id", "exam_rosters", ["student_id"])

    op.create_table(
        "exam_allocations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("exam_session_id", sa.Integer(), sa.ForeignKey("exam_sessions.id"), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("computer_id", sa.Integer(), sa.ForeignKey("computers.id"), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'active'")),
        sa.Column("allocated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_exam_allocations_exam_session_id", "exam_allocations", ["exam_session_id"])
    op.create_index("ix_exam_allocations_student_id", "exam_allocations", ["student_id"])
    op.create_index("ix_exam_allocations_computer_id", "exam_allocations", ["computer_id"])
    op.create_index("ix_exam_allocations_status", "exam_allocations", ["status"])

    op.create_table(
        "exam_attendance",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("exam_session_id", sa.Integer(), sa.ForeignKey("exam_sessions.id"), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("computer_id", sa.Integer(), sa.ForeignKey("computers.id"), nullable=True),
        sa.Column("device_id", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'present'")),
        sa.Column("source", sa.String(length=50), nullable=False, server_default=sa.text("'manual'")),
        sa.Column("marked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_exam_attendance_exam_session_id", "exam_attendance", ["exam_session_id"])
    op.create_index("ix_exam_attendance_student_id", "exam_attendance", ["student_id"])
    op.create_index("ix_exam_attendance_computer_id", "exam_attendance", ["computer_id"])
    op.create_index("ix_exam_attendance_device_id", "exam_attendance", ["device_id"])

    op.create_table(
        "computer_maintenance",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("computer_id", sa.Integer(), sa.ForeignKey("computers.id"), nullable=False),
        sa.Column("reported_by", sa.String(length=128), nullable=True),
        sa.Column("issue", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'open'")),
        sa.Column("reported_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_computer_maintenance_computer_id", "computer_maintenance", ["computer_id"])
    op.create_index("ix_computer_maintenance_status", "computer_maintenance", ["status"])

    op.create_table(
        "backup_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_by", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'created'")),
        sa.Column("notes", sa.Text(), nullable=True),
        *_timestamps(),
    )


def downgrade() -> None:
    op.drop_table("backup_records")
    op.drop_table("computer_maintenance")
    op.drop_table("exam_attendance")
    op.drop_table("exam_allocations")
    op.drop_table("exam_rosters")
    op.drop_table("exam_sessions")
    op.drop_table("attendance_events")
    op.drop_table("allocations")
    op.drop_table("session_students")
    op.drop_table("practical_sessions")
    op.drop_table("computers")
