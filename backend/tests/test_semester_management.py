"""Phase 7: semester activation, rollover, package export/import round-trip."""

import io
import uuid

from openpyxl import load_workbook

from app.database.session import SessionLocal
from app.models.academic import (
    AcademicYear,
    ClassSection,
    FacultyAssignment,
    Semester,
    StudentEnrollment,
    TimetableEntry,
)


def _setup(client, headers):
    tag = uuid.uuid4().hex[:5].upper()
    dept = client.post(
        "/api/academic/departments",
        headers=headers,
        json={"code": f"P7{tag}", "name": f"Phase7 Dept {tag}"},
    )
    assert dept.status_code == 201, dept.text
    year = client.post(
        "/api/academic/academic-years",
        headers=headers,
        json={"name": f"2097-{tag}", "start_year": 2097, "end_year": 2098},
    )
    assert year.status_code == 201, year.text
    sem1 = client.post(
        "/api/academic/semesters",
        headers=headers,
        json={"academic_year_id": year.json()["id"], "name": f"Sem1 {tag}", "semester_number": 1},
    )
    assert sem1.status_code == 201, sem1.text
    sem2 = client.post(
        "/api/academic/semesters",
        headers=headers,
        json={"academic_year_id": year.json()["id"], "name": f"Sem2 {tag}", "semester_number": 2},
    )
    assert sem2.status_code == 201, sem2.text
    section = client.post(
        "/api/academic/class-sections",
        headers=headers,
        json={
            "department_id": dept.json()["id"],
            "semester_id": sem1.json()["id"],
            "name": "A",
            "year_number": 1,
        },
    )
    assert section.status_code == 201, section.text
    subject = client.post(
        "/api/academic/subjects",
        headers=headers,
        json={"code": f"P7S{tag}", "name": "Phase7 Subject", "department_id": dept.json()["id"]},
    )
    assert subject.status_code == 201, subject.text
    practical = client.post(
        "/api/academic/practicals",
        headers=headers,
        json={"subject_id": subject.json()["id"], "code": f"P7P{tag}", "title": "P7 Practical", "description": "Lab"},
    )
    assert practical.status_code == 201, practical.text
    faculty = client.post(
        "/api/auth/users",
        headers=headers,
        json={
            "username": f"p7fac_{tag.lower()}",
            "full_name": "Phase7 Faculty",
            "password": "FacultyPass123!",
            "role": "faculty",
        },
    )
    assert faculty.status_code == 200, faculty.text

    assignment = client.post(
        "/api/academic/faculty-assignments",
        headers=headers,
        json={
            "user_id": faculty.json()["id"],
            "class_section_id": section.json()["id"],
            "subject_id": subject.json()["id"],
            "practical_id": practical.json()["id"],
            "academic_year_id": year.json()["id"],
        },
    )
    assert assignment.status_code == 201, assignment.text

    timetable = client.post(
        "/api/academic/timetable",
        headers=headers,
        json={
            "class_section_id": section.json()["id"],
            "subject_id": subject.json()["id"],
            "practical_id": practical.json()["id"],
            "faculty_user_id": faculty.json()["id"],
            "day_of_week": 0,
            "start_time": "09:00",
            "end_time": "11:00",
            "lab_id": "lab-01",
        },
    )
    assert timetable.status_code == 201, timetable.text

    # Two students via the normal import (also provisions their logins).
    csv_content = (
        "register_no,full_name,email,department_code,year_number,semester_number,section\n"
        f"P7STU{tag}A,Student A,a{tag.lower()}@example.com,{dept.json()['code']},1,1,A\n"
        f"P7STU{tag}B,Student B,b{tag.lower()}@example.com,{dept.json()['code']},1,1,A\n"
    ).encode()
    imported = client.post(
        "/api/students/import",
        headers=headers,
        files={"file": ("students.csv", io.BytesIO(csv_content), "text/csv")},
    )
    assert imported.status_code == 200, imported.text
    assert imported.json()["created"] == 2

    return {
        "tag": tag,
        "dept_code": dept.json()["code"],
        "year_id": year.json()["id"],
        "sem1": sem1.json()["id"],
        "sem2": sem2.json()["id"],
        "section_id": section.json()["id"],
    }


def test_semester_activation_one_active_per_year(api_client, admin_headers):
    ctx = _setup(api_client, admin_headers)
    a1 = api_client.post(f"/api/academic/semesters/{ctx['sem1']}/activate", headers=admin_headers)
    assert a1.status_code == 200 and a1.json()["is_active"] is True
    active = api_client.get("/api/academic/semesters/active", headers=admin_headers)
    assert active.json()["id"] == ctx["sem1"]

    a2 = api_client.post(f"/api/academic/semesters/{ctx['sem2']}/activate", headers=admin_headers)
    assert a2.status_code == 200
    with SessionLocal() as db:
        s1 = db.get(Semester, ctx["sem1"])
        s2 = db.get(Semester, ctx["sem2"])
        assert s1.is_active is False
        assert s2.is_active is True


def test_semester_rollover_copies_without_touching_source(api_client, admin_headers):
    ctx = _setup(api_client, admin_headers)
    res = api_client.post(
        "/api/academic/semesters/rollover",
        headers=admin_headers,
        json={"from_semester_id": ctx["sem1"], "to_semester_id": ctx["sem2"]},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["sections_created"] == 1
    assert body["assignments_created"] == 1
    assert body["enrollments_created"] == 2
    assert body["timetable_created"] == 1

    with SessionLocal() as db:
        target_section = (
            db.query(ClassSection)
            .filter(ClassSection.semester_id == ctx["sem2"], ClassSection.name == "A")
            .first()
        )
        assert target_section is not None
        assert db.query(StudentEnrollment).filter(StudentEnrollment.semester_id == ctx["sem1"]).count() == 2
        assert db.query(StudentEnrollment).filter(StudentEnrollment.semester_id == ctx["sem2"]).count() == 2
        assert db.query(FacultyAssignment).filter(FacultyAssignment.class_section_id == target_section.id).count() == 1
        assert db.query(TimetableEntry).filter(TimetableEntry.class_section_id == target_section.id).count() == 1

    again = api_client.post(
        "/api/academic/semesters/rollover",
        headers=admin_headers,
        json={"from_semester_id": ctx["sem1"], "to_semester_id": ctx["sem2"]},
    )
    assert again.status_code == 200
    assert again.json()["sections_created"] == 0
    assert again.json()["enrollments_created"] == 0
    assert again.json()["timetable_created"] == 0


def test_semester_package_export_import_round_trip(api_client, admin_headers):
    ctx = _setup(api_client, admin_headers)
    exported = api_client.get(
        f"/api/academic/semesters/{ctx['sem1']}/package.xlsx", headers=admin_headers
    )
    assert exported.status_code == 200, exported.text
    wb = load_workbook(io.BytesIO(exported.content), read_only=True)
    assert wb.sheetnames == [
        "Semester",
        "ClassSections",
        "Subjects",
        "Practicals",
        "FacultyAssignments",
        "Timetable",
        "Enrollments",
    ]
    wb.close()

    tag = ctx["tag"]
    form = {
        "new_academic_year_name": f"2099-{tag}",
        "new_start_year": "2099",
        "new_end_year": "2100",
        "new_semester_number": "1",
    }
    imported = api_client.post(
        "/api/academic/semesters/import-package",
        headers=admin_headers,
        files={"file": ("package.xlsx", io.BytesIO(exported.content), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data=form,
    )
    assert imported.status_code == 200, imported.text
    body = imported.json()
    assert body["counts"]["ClassSections"]["created"] == 1
    # Students already exist from the source semester, so they count as
    # updated while their new enrollments are created (asserted in DB below).
    assert body["counts"]["Enrollments"]["created"] + body["counts"]["Enrollments"]["updated"] == 2
    assert body["errors"] == []

    with SessionLocal() as db:
        new_semester = db.get(Semester, body["semester_id"])
        assert new_semester is not None and new_semester.semester_number == 1
        new_year = db.get(AcademicYear, new_semester.academic_year_id)
        assert new_year.name == f"2099-{tag}"
        assert (
            db.query(StudentEnrollment)
            .filter(StudentEnrollment.semester_id == new_semester.id)
            .count()
            == 2
        )
        # Source semester untouched.
        assert db.query(StudentEnrollment).filter(StudentEnrollment.semester_id == ctx["sem1"]).count() == 2

    # Re-importing the same package is idempotent for sections/enrollments.
    again = api_client.post(
        "/api/academic/semesters/import-package",
        headers=admin_headers,
        files={"file": ("package.xlsx", io.BytesIO(exported.content), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data=form,
    )
    assert again.status_code == 200, again.text
    assert again.json()["counts"]["ClassSections"]["created"] == 0
    assert again.json()["counts"]["Enrollments"]["created"] == 0
