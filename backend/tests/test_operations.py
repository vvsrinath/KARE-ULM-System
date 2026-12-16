import pytest

from tests.helpers import new_tag, setup_students


def _create_computers(client, headers, count=3):
    computers = []
    tag = new_tag()
    for index in range(count):
        res = client.post(
            "/api/operations/computers",
            headers=headers,
            json={
                "name": f"PC-{tag}-{index + 1}",
                "hostname": f"pc-{tag}-{index + 1}",
                "ip_address": f"192.168.10.{index + 10}",
            },
        )
        assert res.status_code == 201, res.text
        computers.append(res.json())
    return computers


def test_session_allocation_attendance_and_client_operations(api_client, admin_headers):
    tag = new_tag()
    _, _, students = setup_students(api_client, admin_headers, tag, count=3)
    computers = _create_computers(api_client, admin_headers, count=2)
    assert all(c["status"] == "available" for c in computers)

    session_res = api_client.post(
        "/api/operations/sessions",
        headers=admin_headers,
        json={"title": f"DBMS Lab {tag}"},
    )
    assert session_res.status_code == 201, session_res.text
    session = session_res.json()
    assert session["lab_id"] == "lab-01"
    assert session["status"] == "scheduled"

    # A second session can be created, but only one normal session can be active.
    session2 = api_client.post(
        "/api/operations/sessions",
        headers=admin_headers,
        json={"title": f"OS Lab {tag}"},
    ).json()

    started = api_client.post(f"/api/operations/sessions/{session['id']}/start", headers=admin_headers)
    assert started.status_code == 200
    assert started.json()["status"] == "active"

    conflict = api_client.post(f"/api/operations/sessions/{session2['id']}/start", headers=admin_headers)
    assert conflict.status_code == 409

    for student in students:
        added = api_client.post(
            f"/api/operations/sessions/{session['id']}/students",
            headers=admin_headers,
            json={"student_id": student["id"]},
        )
        assert added.status_code == 201, added.text
    listed_students = api_client.get(
        f"/api/operations/sessions/{session['id']}/students", headers=admin_headers
    )
    assert len(listed_students.json()["items"]) == 3

    # Auto allocate student 1, manual allocate student 2.
    auto = api_client.post(
        f"/api/operations/sessions/{session['id']}/allocate",
        headers=admin_headers,
        json={"mode": "auto"},
    )
    assert auto.status_code == 201, auto.text
    alloc1 = auto.json()
    assert alloc1["status"] == "active"
    assert alloc1["student_id"] == students[0]["id"]

    manual = api_client.post(
        f"/api/operations/sessions/{session['id']}/allocate",
        headers=admin_headers,
        json={
            "mode": "manual",
            "student_id": students[1]["id"],
            "computer_id": computers[1]["id"],
        },
    )
    assert manual.status_code == 201, manual.text
    alloc2 = manual.json()

    # Allocating an already-busy computer is rejected.
    busy = api_client.post(
        f"/api/operations/sessions/{session['id']}/allocate",
        headers=admin_headers,
        json={"mode": "manual", "student_id": students[2]["id"], "computer_id": computers[1]["id"]},
    )
    assert busy.status_code in (400, 409)

    # Attendance requires an active allocation and matching computer.
    wrong_pc = api_client.post(
        "/api/operations/attendance",
        headers=admin_headers,
        json={
            "session_id": session["id"],
            "student_id": students[0]["id"],
            "status": "present",
            "computer_id": computers[1]["id"],
        },
    )
    assert wrong_pc.status_code == 400

    enroll = api_client.post(
        "/api/client/devices/enroll",
        json={"device_id": f"pc-ops-{tag}-0001", "device_name": "Ops PC", "os_info": "Windows 11"},
    )
    assert enroll.status_code == 200
    device_id = f"pc-ops-{tag}-0001"

    attendance = api_client.post(
        "/api/operations/attendance",
        headers=admin_headers,
        json={
            "session_id": session["id"],
            "student_id": students[0]["id"],
            "status": "present",
            "source": "manual",
            "device_id": device_id,
        },
    )
    assert attendance.status_code == 201, attendance.text
    att = attendance.json()
    assert att["computer_id"] == alloc1["computer_id"]
    assert att["status"] == "present"

    attendance_list = api_client.get(
        f"/api/operations/sessions/{session['id']}/attendance", headers=admin_headers
    )
    assert attendance_list.status_code == 200
    assert len(attendance_list.json()["items"]) >= 1

    # Student client gets current session/allocation/attendance and can mark attendance.
    me = api_client.get(f"/api/client/me/session?device_id={device_id}")
    assert me.status_code == 200, me.text
    me_body = me.json()
    assert me_body["session"]["id"] == session["id"]
    assert me_body["allocation"]["computer_id"] == alloc1["computer_id"]
    assert me_body["attendance"]["status"] == "present"

    client_att = api_client.post(
        "/api/client/attendance",
        json={"device_id": device_id, "session_id": session["id"], "status": "present"},
    )
    assert client_att.status_code == 200, client_att.text
    assert client_att.json()["status"] == "present"

    # Release an allocation frees the computer.
    released = api_client.post(
        f"/api/operations/allocations/{alloc2['id']}/release", headers=admin_headers
    )
    assert released.status_code == 200
    assert released.json()["status"] == "released"
    computers_now = api_client.get("/api/operations/computers", headers=admin_headers).json()["items"]
    pc2 = next(c for c in computers_now if c["id"] == computers[1]["id"])
    assert pc2["status"] == "available"

    completed = api_client.post(f"/api/operations/sessions/{session['id']}/complete", headers=admin_headers)
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"
    allocs = api_client.get(
        f"/api/operations/sessions/{session['id']}/allocations", headers=admin_headers
    ).json()["items"]
    assert all(a["status"] == "released" for a in allocs)

    # Now the second session can start after the first is completed.
    assert api_client.post(f"/api/operations/sessions/{session2['id']}/start", headers=admin_headers).status_code == 200
    assert api_client.post(f"/api/operations/sessions/{session2['id']}/complete", headers=admin_headers).status_code == 200


def test_exam_mode_roster_allocation_and_attendance(api_client, admin_headers):
    tag = new_tag()
    _, _, students = setup_students(api_client, admin_headers, tag, count=2)
    _create_computers(api_client, admin_headers, count=2)

    created = api_client.post(
        "/api/operations/exams",
        headers=admin_headers,
        json={"title": f"Internal Exam {tag}", "course_code": "CS201"},
    )
    assert created.status_code == 201, created.text
    exam = created.json()
    assert exam["status"] == "scheduled"

    assert api_client.post(f"/api/operations/exams/{exam['id']}/start", headers=admin_headers).json()["status"] == "active"

    for student in students:
        roster = api_client.post(
            f"/api/operations/exams/{exam['id']}/roster",
            headers=admin_headers,
            json={"student_id": student["id"], "seat_label": f"S{student['id']}"},
        )
        assert roster.status_code == 201, roster.text
    roster_list = api_client.get(f"/api/operations/exams/{exam['id']}/roster", headers=admin_headers)
    assert len(roster_list.json()["items"]) == 2

    alloc = api_client.post(
        f"/api/operations/exams/{exam['id']}/allocate",
        headers=admin_headers,
        json={"mode": "auto"},
    )
    assert alloc.status_code == 201, alloc.text
    alloc_body = alloc.json()
    assert alloc_body["status"] == "active"

    exam_att = api_client.post(
        f"/api/operations/exams/{exam['id']}/attendance",
        headers=admin_headers,
        json={"student_id": alloc_body["student_id"], "status": "present"},
    )
    assert exam_att.status_code == 201, exam_att.text
    assert exam_att.json()["computer_id"] == alloc_body["computer_id"]

    listed_att = api_client.get(f"/api/operations/exams/{exam['id']}/attendance", headers=admin_headers)
    assert len(listed_att.json()["items"]) == 1

    ended = api_client.post(f"/api/operations/exams/{exam['id']}/end", headers=admin_headers)
    assert ended.status_code == 200
    assert ended.json()["status"] == "completed"
    allocs = api_client.get(f"/api/operations/exams/{exam['id']}/allocations", headers=admin_headers)
    assert all(a["status"] == "released" for a in allocs.json()["items"])


def test_maintenance_and_monitoring_overview(api_client, admin_headers):
    computers = _create_computers(api_client, admin_headers, count=1)
    computer = computers[0]

    created = api_client.post(
        "/api/operations/maintenance",
        headers=admin_headers,
        json={"computer_id": computer["id"], "issue": "Keyboard not working", "reported_by": "Faculty"},
    )
    assert created.status_code == 201, created.text
    maintenance = created.json()
    assert maintenance["status"] == "open"

    updated_pc = next(
        c
        for c in api_client.get("/api/operations/computers", headers=admin_headers).json()["items"]
        if c["id"] == computer["id"]
    )
    assert updated_pc["status"] == "maintenance"

    resolved = api_client.post(
        f"/api/operations/maintenance/{maintenance['id']}/resolve",
        headers=admin_headers,
        json={"resolution_notes": "Replaced keyboard"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"

    updated_pc = next(
        c
        for c in api_client.get("/api/operations/computers", headers=admin_headers).json()["items"]
        if c["id"] == computer["id"]
    )
    assert updated_pc["status"] == "available"

    overview = api_client.get("/api/operations/monitoring/overview", headers=admin_headers)
    assert overview.status_code == 200
    body = overview.json()
    for field in (
        "total_devices",
        "online_devices",
        "active_sessions",
        "active_allocations",
        "active_exam_sessions",
        "computers_total",
        "computers_in_maintenance",
        "generated_at",
        "total_computers",
        "online",
        "offline",
        "pending_devices",
    ):
        assert field in body
    assert body["total_computers"] >= 1


def test_websocket_live_lab_status_requires_valid_faculty_or_admin_token(api_client, admin_token):
    def denied(url: str) -> bool:
        try:
            with api_client.websocket_connect(url) as websocket:
                try:
                    websocket.receive_json()
                except Exception:
                    return True
        except Exception:
            return True
        return False

    assert denied("/ws/lab-status")
    assert denied("/ws/lab-status?token=invalid.token")

    with api_client.websocket_connect(f"/ws/lab-status?token={admin_token}") as websocket:
        first = websocket.receive_json()
        assert first["type"] == "connected"
