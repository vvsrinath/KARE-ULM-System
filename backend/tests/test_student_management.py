"""Student edit/deactivate from the dashboard (linked login kept in sync)."""

import uuid

from app.database.session import SessionLocal
from app.models.user import User


def _seed_student(client, headers):
    tag = uuid.uuid4().hex[:5].upper()
    dept = client.post("/api/academic/departments", headers=headers,
                       json={"code": f"SM{tag}", "name": f"Student Mgmt {tag}"})
    assert dept.status_code == 201, dept.text
    year = client.post("/api/academic/academic-years", headers=headers,
                       json={"name": f"2096-{tag}", "start_year": 2096, "end_year": 2097})
    sem = client.post("/api/academic/semesters", headers=headers,
                      json={"academic_year_id": year.json()["id"], "name": f"SM Sem {tag}", "semester_number": 1})
    section = client.post("/api/academic/class-sections", headers=headers, json={
        "department_id": dept.json()["id"], "semester_id": sem.json()["id"], "name": "A", "year_number": 1})
    for r in (year, sem, section):
        assert r.status_code == 201, r.text
    import io
    csv_content = (
        "register_no,full_name,email,department_code,year_number,semester_number,section\n"
        f"SM{tag}001,Original Name,old@example.com,{dept.json()['code']},1,1,A\n"
    ).encode()
    imported = client.post("/api/students/import", headers=headers,
                           files={"file": ("s.csv", io.BytesIO(csv_content), "text/csv")})
    assert imported.status_code == 200 and imported.json()["created"] == 1, imported.text
    students = client.get("/api/students", headers=headers).json()["items"]
    student = next(s for s in students if s["register_no"] == f"SM{tag}001")
    return student, dept.json()


def test_patch_student_updates_and_syncs_login(api_client, admin_headers):
    student, dept = _seed_student(api_client, admin_headers)
    res = api_client.patch(
        f"/api/students/{student['id']}",
        headers=admin_headers,
        json={"full_name": "Renamed Student", "email": "new@example.com", "is_active": False},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["full_name"] == "Renamed Student"
    assert body["email"] == "new@example.com"
    assert body["is_active"] is False

    # Linked login account follows name + active state and can no longer sign in.
    with SessionLocal() as db:
        linked = db.query(User).filter(User.username == student["register_no"]).first()
        assert linked is not None
        assert linked.full_name == "Renamed Student"
        assert linked.is_active is False

    # Reactivate restores sign-in eligibility (password = register number initially).
    reactivated = api_client.patch(f"/api/students/{student['id']}", headers=admin_headers, json={"is_active": True})
    assert reactivated.status_code == 200 and reactivated.json()["is_active"] is True


def test_patch_student_unknown_department_and_student_role_forbidden(api_client, admin_headers):
    student, _dept = _seed_student(api_client, admin_headers)
    bad = api_client.patch(f"/api/students/{student['id']}", headers=admin_headers, json={"department_id": 999999})
    assert bad.status_code == 400

    login = api_client.post("/api/v1/auth/login", json={
        "username": student["register_no"], "password": student["register_no"],
    })
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    forbidden = api_client.patch(f"/api/students/{student['id']}", headers=headers, json={"full_name": "Nope"})
    assert forbidden.status_code == 403

    missing = api_client.patch("/api/students/999999", headers=admin_headers, json={"full_name": "Ghost"})
    assert missing.status_code == 404
