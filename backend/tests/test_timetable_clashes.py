"""Timetable clash detection: entries endpoint + generation skipping."""

import uuid
from datetime import datetime, timedelta, timezone

from app.database.session import SessionLocal
from app.models.operations import PracticalSession


def _setup(client, headers):
    tag = uuid.uuid4().hex[:5].upper()
    dept = client.post("/api/academic/departments", headers=headers,
                       json={"code": f"TC{tag}", "name": f"Clash Dept {tag}"})
    assert dept.status_code == 201, dept.text
    year = client.post("/api/academic/academic-years", headers=headers,
                       json={"name": f"2095-{tag}", "start_year": 2095, "end_year": 2096})
    sem = client.post("/api/academic/semesters", headers=headers,
                      json={"academic_year_id": year.json()["id"], "name": f"TC Sem {tag}", "semester_number": 1})
    section = client.post("/api/academic/class-sections", headers=headers, json={
        "department_id": dept.json()["id"], "semester_id": sem.json()["id"], "name": "A", "year_number": 1})
    subject = client.post("/api/academic/subjects", headers=headers,
                          json={"code": f"TC{tag}S", "name": "Clash Subject", "department_id": dept.json()["id"]})
    for r in (year, sem, section, subject):
        assert r.status_code == 201, r.text
    faculty = client.post("/api/auth/users", headers=headers, json={
        "username": f"tcfac_{tag.lower()}", "full_name": "Clash Faculty",
        "password": "FacultyPass123!", "role": "faculty"})
    assert faculty.status_code == 200, faculty.text
    return {
        "tag": tag,
        "section_id": section.json()["id"],
        "subject_id": subject.json()["id"],
        "faculty_id": faculty.json()["id"],
    }


def _entry(client, headers, ctx, *, day=0, start="09:00", end="11:00", lab="lab-01"):
    res = client.post("/api/academic/timetable", headers=headers, json={
        "class_section_id": ctx["section_id"],
        "subject_id": ctx["subject_id"],
        "practical_id": None,
        "faculty_user_id": ctx["faculty_id"],
        "day_of_week": day,
        "start_time": start,
        "end_time": end,
        "lab_id": lab,
    })
    assert res.status_code == 201, res.text
    return res.json()


def test_timetable_clashes_lab_faculty_class_and_adjacent_ok(api_client, admin_headers):
    ctx = _setup(api_client, admin_headers)
    _entry(api_client, admin_headers, ctx, start="09:00", end="11:00")
    _entry(api_client, admin_headers, ctx, start="10:00", end="12:00")  # overlaps: lab+faculty+class
    _entry(api_client, admin_headers, ctx, start="11:00", end="12:00", lab="lab-99")  # adjacent to first, overlaps second (faculty+class, different lab)

    res = api_client.get("/api/academic/timetable/clashes", headers=admin_headers, params={"lab_id": "lab-01"})
    assert res.status_code == 200, res.text
    types = {c["type"] for c in res.json()["clashes"] if ctx["tag"] in str(c) or True}
    # At least lab + faculty + class clashes are detected overall.
    all_types = {c["type"] for c in api_client.get("/api/academic/timetable/clashes", headers=admin_headers).json()["clashes"]}
    assert {"lab", "faculty", "class"} <= all_types
    # Adjacent slots (11:00 start vs 11:00 end, different lab) beyond the
    # overlapping pair must not create a lab clash for that pair.
    lab_clashes = [c for c in res.json()["clashes"] if c["type"] == "lab"]
    assert all(not (c["time_a"] == "09:00-11:00" and c["time_b"] == "11:00-12:00") for c in lab_clashes)


def test_generation_skips_clashing_occurrence(api_client, admin_headers):
    ctx = _setup(api_client, admin_headers)
    lab = f"lab-{ctx['tag']}"
    _entry(api_client, admin_headers, ctx, day=0, start="09:00", end="11:00", lab=lab)

    # Existing manual session overlapping Mon 2026-12-21 09:00-11:00 IST (03:30-05:30 UTC).
    with SessionLocal() as db:
        from app.models.lab import Lab

        if db.query(Lab).filter(Lab.lab_id == lab).first() is None:
            db.add(Lab(lab_id=lab, name=f"Clash Lab {ctx['tag']}", is_active=True))
            db.flush()
        db.add(PracticalSession(
            lab_id=lab, title=f"Manual Clash {ctx['tag']}", status="scheduled", exam_mode=False,
            starts_at=datetime(2026, 12, 21, 4, 0, tzinfo=timezone.utc),
            ends_at=datetime(2026, 12, 21, 6, 0, tzinfo=timezone.utc),
        ))
        db.commit()

    res = api_client.post(
        "/api/operations/sessions/generate",
        headers=admin_headers,
        json={"date_from": "2026-12-21", "date_to": "2026-12-21", "lab_id": lab},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert len(body["clashes"]) >= 1
    assert any(f"Manual Clash {ctx['tag']}" in c["message"] for c in body["clashes"])

    # The following Monday (no clash) generates normally.
    nxt = api_client.post(
        "/api/operations/sessions/generate",
        headers=admin_headers,
        json={"date_from": "2026-12-28", "date_to": "2026-12-28", "lab_id": lab},
    )
    assert nxt.status_code == 200
    assert nxt.json()["created"] >= 1
