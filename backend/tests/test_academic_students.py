import csv
import io
import uuid

from openpyxl import Workbook


def _create_department_and_year(client, headers, tag):
    dept = client.post(
        "/api/academic/departments",
        headers=headers,
        json={"code": f"CSE{tag}", "name": f"Computer Science {tag}"},
    )
    assert dept.status_code == 201, dept.text
    year = client.post(
        "/api/academic/academic-years",
        headers=headers,
        json={"name": f"2025-{tag}", "start_year": 2025, "end_year": 2026},
    )
    assert year.status_code == 201, year.text
    return dept.json(), year.json()


def test_academic_crud_and_validation(api_client, admin_headers):
    tag = uuid.uuid4().hex[:5].upper()
    dept, year = _create_department_and_year(api_client, admin_headers, tag)

    # Duplicate department code is rejected.
    dup = api_client.post(
        "/api/academic/departments",
        headers=admin_headers,
        json={"code": dept["code"], "name": "Duplicate"},
    )
    assert dup.status_code == 409

    semester = api_client.post(
        "/api/academic/semesters",
        headers=admin_headers,
        json={
            "academic_year_id": year["id"],
            "name": f"Semester 5 {tag}",
            "semester_number": 5,
        },
    )
    assert semester.status_code == 201, semester.text
    semester_id = semester.json()["id"]

    section = api_client.post(
        "/api/academic/class-sections",
        headers=admin_headers,
        json={
            "department_id": dept["id"],
            "semester_id": semester_id,
            "name": "A",
            "year_number": 3,
        },
    )
    assert section.status_code == 201, section.text

    subject = api_client.post(
        "/api/academic/subjects",
        headers=admin_headers,
        json={"code": f"CS{tag}", "name": "Data Structures", "department_id": dept["id"]},
    )
    assert subject.status_code == 201, subject.text

    practical = api_client.post(
        "/api/academic/practicals",
        headers=admin_headers,
        json={
            "subject_id": subject.json()["id"],
            "code": f"P{tag}",
            "title": "Data Structures Lab",
            "description": "Implement stacks and queues",
        },
    )
    assert practical.status_code == 201, practical.text

    faculty = api_client.post(
        "/api/auth/users",
        headers=admin_headers,
        json={
            "username": f"fac_{tag}",
            "full_name": "Faculty Member",
            "password": "FacultyPass123!",
            "role": "faculty",
        },
    )
    assert faculty.status_code == 200, faculty.text
    user_id = faculty.json()["id"]

    assignment = api_client.post(
        "/api/academic/faculty-assignments",
        headers=admin_headers,
        json={
            "user_id": user_id,
            "class_section_id": section.json()["id"],
            "subject_id": subject.json()["id"],
            "practical_id": practical.json()["id"],
            "academic_year_id": year["id"],
        },
    )
    assert assignment.status_code == 201, assignment.text

    bad_time = api_client.post(
        "/api/academic/timetable",
        headers=admin_headers,
        json={
            "class_section_id": section.json()["id"],
            "subject_id": subject.json()["id"],
            "faculty_user_id": user_id,
            "day_of_week": 1,
            "start_time": "11:00",
            "end_time": "10:00",
        },
    )
    assert bad_time.status_code == 400

    timetable = api_client.post(
        "/api/academic/timetable",
        headers=admin_headers,
        json={
            "class_section_id": section.json()["id"],
            "subject_id": subject.json()["id"],
            "practical_id": practical.json()["id"],
            "faculty_user_id": user_id,
            "day_of_week": 1,
            "start_time": "09:00",
            "end_time": "10:00",
        },
    )
    assert timetable.status_code == 201, timetable.text

    # List endpoints return real records.
    for path, expected_id in [
        ("/api/academic/departments", dept["id"]),
        ("/api/academic/academic-years", year["id"]),
        ("/api/academic/semesters", semester_id),
        ("/api/academic/class-sections", section.json()["id"]),
        ("/api/academic/subjects", subject.json()["id"]),
        ("/api/academic/practicals", practical.json()["id"]),
        ("/api/academic/faculty-assignments", assignment.json()["id"]),
        ("/api/academic/timetable", timetable.json()["id"]),
    ]:
        listed = api_client.get(path, headers=admin_headers)
        assert listed.status_code == 200, listed.text
        assert any(item["id"] == expected_id for item in listed.json()["items"])

    updated = api_client.patch(
        f"/api/academic/subjects/{subject.json()['id']}",
        headers=admin_headers,
        json={"name": "Advanced Data Structures"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Advanced Data Structures"

    # Delete is a soft deactivate and historical records are retained.
    deleted = api_client.delete(
        f"/api/academic/departments/{dept['id']}",
        headers=admin_headers,
    )
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deactivated"
    listed = api_client.get("/api/academic/departments", headers=admin_headers).json()["items"]
    row = next(item for item in listed if item["id"] == dept["id"])
    assert row["is_active"] is False


def _seed_section(client, headers, tag):
    dept, year = _create_department_and_year(client, headers, tag)
    semester = client.post(
        "/api/academic/semesters",
        headers=headers,
        json={"academic_year_id": year["id"], "name": f"Semester 3 {tag}", "semester_number": 3},
    ).json()
    section = client.post(
        "/api/academic/class-sections",
        headers=headers,
        json={
            "department_id": dept["id"],
            "semester_id": semester["id"],
            "name": "B",
            "year_number": 2,
        },
    )
    assert section.status_code == 201, section.text
    return dept, year, semester, section.json()


def test_student_csv_import_and_detail(api_client, admin_headers):
    tag = uuid.uuid4().hex[:5].upper()
    dept, _, _, _ = _seed_section(api_client, admin_headers, tag)

    csv_body = (
        "register_no,full_name,email,department_code,year_number,semester_number,section\n"
        f"REG{tag}001,Alice Kumar,alice{tag}@example.edu,{dept['code']},2,3,B\n"
        f"REG{tag}002,Bob Raj,,{dept['code']},2,3,B\n"
        f"REG{tag}003,Bad Row,,UNKNOWN{tag},2,3,B\n"
        f",Missing Reg,,{dept['code']},2,3,B\n"
    )
    res = api_client.post(
        "/api/students/import",
        headers=admin_headers,
        files={"file": ("students.csv", csv_body.encode("utf-8"), "text/csv")},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["created"] == 2
    assert body["updated"] == 0
    assert len(body["errors"]) == 2

    # Re-import updates existing student instead of duplicating.
    csv_update = (
        "register_no,full_name,email,department_code,year_number,semester_number,section\n"
        f"REG{tag}001,Alice Kumar Updated,alice2{tag}@example.edu,{dept['code']},2,3,B\n"
    )
    res2 = api_client.post(
        "/api/students/import",
        headers=admin_headers,
        files={"file": ("students.csv", csv_update.encode("utf-8"), "text/csv")},
    )
    assert res2.status_code == 200
    assert res2.json()["updated"] == 1

    listed = api_client.get("/api/students", headers=admin_headers)
    assert listed.status_code == 200
    matches = [s for s in listed.json()["items"] if s["register_no"] == f"REG{tag}001"]
    assert len(matches) == 1
    assert matches[0]["full_name"] == "Alice Kumar Updated"

    detail = api_client.get(f"/api/students/{matches[0]['id']}", headers=admin_headers)
    assert detail.status_code == 200
    detail_body = detail.json()
    assert len(detail_body["enrollments"]) == 1
    assert detail_body["enrollments"][0]["status"] == "active"


def test_student_xlsx_import(api_client, admin_headers):
    tag = uuid.uuid4().hex[:5].upper()
    dept, _, _, _ = _seed_section(api_client, admin_headers, tag)

    wb = Workbook()
    ws = wb.active
    ws.append(["register_no", "full_name", "email", "department_code", "year_number", "semester_number", "section"])
    ws.append([f"XLS{tag}01", "Xlsx Student", f"x{tag}@example.edu", dept["code"], 2, 3, "B"])
    buffer = io.BytesIO()
    wb.save(buffer)

    res = api_client.post(
        "/api/students/import",
        headers=admin_headers,
        files={
            "file": (
                "students.xlsx",
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert res.status_code == 200, res.text
    assert res.json()["created"] == 1
    assert res.json()["errors"] == []


def test_student_import_rejects_missing_columns(api_client, admin_headers):
    res = api_client.post(
        "/api/students/import",
        headers=admin_headers,
        files={"file": ("bad.csv", b"register_no,full_name\n1,Test\n", "text/csv")},
    )
    assert res.status_code == 400
    assert "Missing required columns" in res.json()["detail"]
