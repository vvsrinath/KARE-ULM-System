import uuid


def setup_academic_section(client, headers, tag):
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
    semester = client.post(
        "/api/academic/semesters",
        headers=headers,
        json={"academic_year_id": year.json()["id"], "name": f"Semester 4 {tag}", "semester_number": 4},
    )
    assert semester.status_code == 201, semester.text
    section = client.post(
        "/api/academic/class-sections",
        headers=headers,
        json={
            "department_id": dept.json()["id"],
            "semester_id": semester.json()["id"],
            "name": "A",
            "year_number": 2,
        },
    )
    assert section.status_code == 201, section.text
    return dept.json(), section.json()


def setup_students(client, headers, tag, count=2):
    dept, section = setup_academic_section(client, headers, tag)
    rows = [
        "register_no,full_name,email,department_code,year_number,semester_number,section"
    ]
    registers = []
    for index in range(count):
        register_no = f"REG{tag}{index + 1:02d}"
        registers.append(register_no)
        rows.append(
            f"{register_no},Student {index + 1} {tag},student{index + 1}{tag}@example.edu,"
            f"{dept['code']},2,4,A"
        )
    res = client.post(
        "/api/students/import",
        headers=headers,
        files={"file": ("students.csv", ("\n".join(rows) + "\n").encode(), "text/csv")},
    )
    assert res.status_code == 200, res.text
    assert res.json()["created"] == count, res.text
    listed = client.get("/api/students", headers=headers)
    assert listed.status_code == 200
    students = [
        student
        for student in listed.json()["items"]
        if student["register_no"] in registers
    ]
    students.sort(key=lambda s: s["register_no"])
    return dept, section, students


def new_tag():
    return uuid.uuid4().hex[:6].upper()
