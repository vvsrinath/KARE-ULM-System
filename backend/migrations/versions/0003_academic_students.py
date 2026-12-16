"""academic and student master data

Revision ID: 0003_academic_students
Revises: 0002_student_devices
Create Date: 2026-12-16 02:00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_academic_students"
down_revision: Union[str, Sequence[str], None] = "0002_student_devices"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "departments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
    )
    op.create_index("ix_departments_code", "departments", ["code"], unique=True)

    op.create_table(
        "academic_years",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=32), nullable=False),
        sa.Column("start_year", sa.Integer(), nullable=False),
        sa.Column("end_year", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
    )
    op.create_index("ix_academic_years_name", "academic_years", ["name"], unique=True)

    op.create_table(
        "semesters",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("academic_year_id", sa.Integer(), sa.ForeignKey("academic_years.id"), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("semester_number", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
        sa.UniqueConstraint("academic_year_id", "semester_number", name="uq_semester_year_number"),
    )
    op.create_index("ix_semesters_academic_year_id", "semesters", ["academic_year_id"])

    op.create_table(
        "class_sections",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("department_id", sa.Integer(), sa.ForeignKey("departments.id"), nullable=False),
        sa.Column("semester_id", sa.Integer(), sa.ForeignKey("semesters.id"), nullable=False),
        sa.Column("name", sa.String(length=32), nullable=False),
        sa.Column("year_number", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
        sa.UniqueConstraint("department_id", "semester_id", "year_number", "name", name="uq_class_section"),
    )
    op.create_index("ix_class_sections_department_id", "class_sections", ["department_id"])
    op.create_index("ix_class_sections_semester_id", "class_sections", ["semester_id"])

    op.create_table(
        "subjects",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("department_id", sa.Integer(), sa.ForeignKey("departments.id"), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
    )
    op.create_index("ix_subjects_code", "subjects", ["code"], unique=True)
    op.create_index("ix_subjects_department_id", "subjects", ["department_id"])

    op.create_table(
        "practicals",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("subject_id", sa.Integer(), sa.ForeignKey("subjects.id"), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
    )
    op.create_index("ix_practicals_code", "practicals", ["code"], unique=True)
    op.create_index("ix_practicals_subject_id", "practicals", ["subject_id"])

    op.create_table(
        "faculty_assignments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("class_section_id", sa.Integer(), sa.ForeignKey("class_sections.id"), nullable=False),
        sa.Column("subject_id", sa.Integer(), sa.ForeignKey("subjects.id"), nullable=True),
        sa.Column("practical_id", sa.Integer(), sa.ForeignKey("practicals.id"), nullable=True),
        sa.Column("academic_year_id", sa.Integer(), sa.ForeignKey("academic_years.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
        sa.UniqueConstraint(
            "user_id",
            "class_section_id",
            "subject_id",
            "practical_id",
            "academic_year_id",
            name="uq_faculty_assignment",
        ),
    )
    op.create_index("ix_faculty_assignments_user_id", "faculty_assignments", ["user_id"])
    op.create_index("ix_faculty_assignments_class_section_id", "faculty_assignments", ["class_section_id"])
    op.create_index("ix_faculty_assignments_subject_id", "faculty_assignments", ["subject_id"])
    op.create_index("ix_faculty_assignments_practical_id", "faculty_assignments", ["practical_id"])
    op.create_index("ix_faculty_assignments_academic_year_id", "faculty_assignments", ["academic_year_id"])

    op.create_table(
        "timetable_entries",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("class_section_id", sa.Integer(), sa.ForeignKey("class_sections.id"), nullable=False),
        sa.Column("subject_id", sa.Integer(), sa.ForeignKey("subjects.id"), nullable=False),
        sa.Column("practical_id", sa.Integer(), sa.ForeignKey("practicals.id"), nullable=True),
        sa.Column("faculty_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("day_of_week", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.String(length=5), nullable=False),
        sa.Column("end_time", sa.String(length=5), nullable=False),
        sa.Column("lab_id", sa.String(length=64), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
    )
    op.create_index("ix_timetable_entries_class_section_id", "timetable_entries", ["class_section_id"])
    op.create_index("ix_timetable_entries_subject_id", "timetable_entries", ["subject_id"])
    op.create_index("ix_timetable_entries_practical_id", "timetable_entries", ["practical_id"])
    op.create_index("ix_timetable_entries_faculty_user_id", "timetable_entries", ["faculty_user_id"])
    op.create_index("ix_timetable_entries_lab_id", "timetable_entries", ["lab_id"])

    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("register_no", sa.String(length=64), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("department_id", sa.Integer(), sa.ForeignKey("departments.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        *_timestamps(),
    )
    op.create_index("ix_students_register_no", "students", ["register_no"], unique=True)
    op.create_index("ix_students_department_id", "students", ["department_id"])

    op.create_table(
        "student_enrollments",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("academic_year_id", sa.Integer(), sa.ForeignKey("academic_years.id"), nullable=False),
        sa.Column("semester_id", sa.Integer(), sa.ForeignKey("semesters.id"), nullable=False),
        sa.Column("class_section_id", sa.Integer(), sa.ForeignKey("class_sections.id"), nullable=False),
        sa.Column("enrolled_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'active'")),
        *_timestamps(),
        sa.UniqueConstraint(
            "student_id",
            "academic_year_id",
            "semester_id",
            "class_section_id",
            name="uq_student_enrollment",
        ),
    )
    op.create_index("ix_student_enrollments_student_id", "student_enrollments", ["student_id"])
    op.create_index("ix_student_enrollments_academic_year_id", "student_enrollments", ["academic_year_id"])
    op.create_index("ix_student_enrollments_semester_id", "student_enrollments", ["semester_id"])
    op.create_index("ix_student_enrollments_class_section_id", "student_enrollments", ["class_section_id"])


def downgrade() -> None:
    op.drop_table("student_enrollments")
    op.drop_table("students")
    op.drop_table("timetable_entries")
    op.drop_table("faculty_assignments")
    op.drop_table("practicals")
    op.drop_table("subjects")
    op.drop_table("class_sections")
    op.drop_table("semesters")
    op.drop_table("academic_years")
    op.drop_table("departments")
