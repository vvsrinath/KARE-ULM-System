"""Admin sheet templates and one-click workbook upload.

The administrator downloads a sheet, sends it to faculty/students to fill,
then uploads the filled workbook in one click. The latest uploaded sheet
is the source of truth:

- Faculty rows upsert by username (name, role, active, optional new password).
- Student rows upsert by register number through the existing student
  importer (name, email, department, class enrollment).
- People missing from the latest sheet are deactivated (never deleted;
  the sole administrator can never be deactivated or demoted).

Only the administrator may use these endpoints.
"""

from __future__ import annotations

import csv
import io
import secrets
from pathlib import Path
from types import SimpleNamespace

from fastapi import HTTPException, UploadFile
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

from app.models.academic import Student
from app.models.system import AuditLog
from app.models.user import User
from app.schemas.auth import UserCreate
from app.security.auth import get_role_name, hash_password, revoke_user_sessions
from app.services import auth_service, student_service

FACULTY_HEADERS = ["username", "full_name", "role", "active", "temporary_password"]
COMPUTER_HEADERS = ["name", "mac_address", "ip_address", "hostname", "status", "lab_id", "specs"]
STUDENT_HEADERS = [
    "register_no",
    "full_name",
    "email",
    "department_code",
    "year_number",
    "semester_number",
    "section",
]

_HEADER_FILL = PatternFill("solid", fgColor="0F2F66")
_HEADER_FONT = Font(color="FFFFFF", bold=True)


def _normalize_header(name: str) -> str:
    return str(name or "").strip().lower().replace(" ", "_")


def _style_sheet(ws, headers: list[str], widths: list[int]) -> None:
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
    for index, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(index)].width = width
    ws.freeze_panes = "A2"
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def _fill_faculty(ws, *, example: bool = True):
    _style_sheet(ws, FACULTY_HEADERS, [18, 28, 12, 10, 22])
    if example:
        ws.append(["jane.faculty", "Dr Jane Example", "faculty", "yes", ""])
    return ws


def _fill_students(ws, *, example: bool = True):
    _style_sheet(ws, STUDENT_HEADERS, [16, 28, 28, 16, 13, 16, 10])
    if example:
        ws.append(["EXAMPLE001", "Example Student", "student@example.com", "CSE", 1, 1, "A"])
    return ws


def _fill_computers(ws, *, example: bool = True):
    _style_sheet(ws, COMPUTER_HEADERS, [16, 20, 16, 18, 13, 12, 24])
    if example:
        ws.append(["PC-01", "AA:BB:CC:DD:EE:01", "192.168.1.21", "LAB-PC-01", "available", "lab-01", ""])
    return ws


def _fill_instructions(ws):
    lines = [
        ("KARE ULM - Faculty & Student sheet", True),
        ("", False),
        ("Send this file to faculty and students. They fill ONLY their own row, then send it back.", False),
        ("The administrator uploads the filled file here in one click (Admin page).", False),
        ("The latest uploaded sheet is followed: new people are added, changed details are updated.", False),
        ("", False),
        ("Faculty sheet columns: username, full_name, role (faculty), active (yes/no), temporary_password (only for NEW faculty; leave blank to generate one).", False),
        ("Students sheet columns: register_no, full_name, email, department_code, year_number, semester_number, section.", False),
        ("Department codes and sections must already exist in the dashboard (Departments / Classes & Sections).", False),
        ("Computers sheet columns: name, mac_address, ip_address, hostname, status (available/offline/maintenance), lab_id, specs. One computer per row; MAC like AA:BB:CC:DD:EE:FF.", False),
        ("Delete the EXAMPLE rows before uploading, or they will be imported as real people/computers.", False),
    ]
    for text, bold in lines:
        ws.append([text])
        if bold:
            ws.cell(row=ws.max_row, column=1).font = Font(bold=True, size=14)
    ws.column_dimensions["A"].width = 110
    return ws


def _workbook_bytes(kind: str) -> bytes:
    wb = Workbook()
    default_ws = wb.active
    if kind == "combined":
        default_ws.title = "Instructions"
        _fill_instructions(default_ws)
        _fill_faculty(wb.create_sheet("Faculty"))
        _fill_students(wb.create_sheet("Students"))
        _fill_computers(wb.create_sheet("Computers"))
    elif kind == "faculty":
        default_ws.title = "Faculty"
        _fill_faculty(default_ws)
    elif kind == "students":
        default_ws.title = "Students"
        _fill_students(default_ws)
    elif kind == "computers":
        default_ws.title = "Computers"
        _fill_computers(default_ws)
    else:  # pragma: no cover - guarded by route
        raise HTTPException(status_code=400, detail=f"Unknown sheet template: {kind}")
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def faculty_template() -> bytes:
    return _workbook_bytes("faculty")


def students_template() -> bytes:
    return _workbook_bytes("students")


def combined_template() -> bytes:
    return _workbook_bytes("combined")


def computers_template() -> bytes:
    return _workbook_bytes("computers")


def _read_sheet_rows(ws) -> tuple[list[str], list[dict]]:
    rows_iter = ws.iter_rows(values_only=True)
    try:
        header_row = next(rows_iter)
    except StopIteration:
        return [], []
    headers = [_normalize_header(str(h or "")) for h in header_row]
    rows: list[dict] = []
    for row in rows_iter:
        values = {
            headers[i]: ("" if i >= len(row) or row[i] is None else str(row[i]).strip())
            for i in range(len(headers))
            if headers[i]
        }
        if any(values.values()):
            rows.append(values)
    return headers, rows


def _truthy(value: str) -> bool:
    return str(value or "").strip().lower() in {"yes", "true", "1", "active", "y"}


def _audit(db: Session, *, actor_id: str | None, action: str, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type="admin_sheet", entity_id=None, details=details))


def _is_only_admin(db: Session, user: User) -> bool:
    return auth_service._is_last_admin(db, user)  # noqa: SLF001 - shared rule


def import_faculty_rows(db: Session, rows: list[dict], *, actor_id: str, deactivate_missing: bool) -> dict:
    created = updated = unchanged = deactivated = 0
    errors: list[dict] = []
    new_passwords: list[dict] = []
    seen_usernames: set[str] = set()

    for idx, row in enumerate(rows, start=2):
        username = (row.get("username") or "").strip()
        full_name = (row.get("full_name") or "").strip()
        role_name = (row.get("role") or "faculty").strip().lower() or "faculty"
        temp_password = (row.get("temporary_password") or "").strip()
        active_raw = (row.get("active") or "yes").strip()
        is_active = _truthy(active_raw) if active_raw else True
        if active_raw.lower() in {"no", "false", "0", "inactive", "n"}:
            is_active = False

        if not username or not full_name:
            errors.append({"row": idx, "username": username or None, "error": "username and full_name are required"})
            continue
        if role_name == "admin":
            errors.append({"row": idx, "username": username, "error": "The administrator account cannot be created or changed from a sheet"})
            continue
        if role_name not in {"faculty", "student"}:
            errors.append({"row": idx, "username": username, "error": f"Unknown role: {role_name}"})
            continue
        seen_usernames.add(username)

        existing = db.query(User).filter(User.username == username).first()
        if existing is None:
            password = temp_password or secrets.token_urlsafe(12)
            if len(password) < 8:
                errors.append({"row": idx, "username": username, "error": "temporary_password must be at least 8 characters"})
                continue
            try:
                auth_service.create_user(
                    db,
                    UserCreate(username=username, full_name=full_name, password=password, role=role_name, is_active=is_active),
                    actor_id=actor_id,
                )
            except HTTPException as exc:
                errors.append({"row": idx, "username": username, "error": str(exc.detail)})
                continue
            created += 1
            new_passwords.append({"username": username, "password": password, "note": "Give this temporary password to the person once; ask them to keep it safe."})
            continue

        changed = False
        if get_role_name(db, existing.role_id) == "admin":
            # Administrator accounts are never changed by a sheet.
            unchanged += 1
            continue
        if existing.full_name != full_name:
            existing.full_name = full_name
            changed = True
        role = auth_service._role_by_name(db, role_name)  # noqa: SLF001
        if existing.role_id != role.id:
            existing.role_id = role.id
            changed = True
        if existing.is_active != is_active:
            existing.is_active = is_active
            changed = True
        if temp_password:
            if len(temp_password) < 8:
                errors.append({"row": idx, "username": username, "error": "temporary_password must be at least 8 characters"})
                continue
            existing.password_hash = hash_password(temp_password)
            changed = True
            revoke_user_sessions(db, existing.user_id)
        db.add(existing)
        if changed:
            updated += 1
        else:
            unchanged += 1

    if deactivate_missing:
        admin_role = auth_service._admin_role(db)  # noqa: SLF001
        query = db.query(User)
        if admin_role is not None:
            query = query.filter(User.role_id != admin_role.id)
        for user in query.all():
            if user.username not in seen_usernames and user.is_active:
                user.is_active = False
                db.add(user)
                revoke_user_sessions(db, user.user_id)
                deactivated += 1

    _audit(db, actor_id=actor_id, action="admin_sheet_faculty_uploaded", details=f"created={created};updated={updated};deactivated={deactivated};errors={len(errors)}")
    db.commit()
    return {
        "created": created,
        "updated": updated,
        "unchanged": unchanged,
        "deactivated": deactivated,
        "errors": errors,
        "new_passwords": new_passwords,
    }


def import_student_rows(db: Session, rows: list[dict], *, actor_id: str, deactivate_missing: bool) -> dict:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=STUDENT_HEADERS)
    writer.writeheader()
    seen: set[str] = set()
    for row in rows:
        writer.writerow({h: row.get(h, "") for h in STUDENT_HEADERS})
        register_no = (row.get("register_no") or "").strip()
        if register_no:
            seen.add(register_no)
    fake_file = SimpleNamespace(file=io.BytesIO(buffer.getvalue().encode("utf-8")), filename="students.csv")
    result = student_service.import_students(db, fake_file, actor_id=actor_id)  # type: ignore[arg-type]

    deactivated = 0
    if deactivate_missing and seen:
        for student in db.query(Student).all():
            if student.register_no not in seen and student.is_active:
                student.is_active = False
                db.add(student)
                deactivated += 1
        _audit(db, actor_id=actor_id, action="admin_sheet_students_synced", details=f"deactivated={deactivated}")
        db.commit()

    return {
        "created": result.created,
        "updated": result.updated,
        "skipped": result.skipped,
        "deactivated": deactivated,
        "errors": [{"row": e.row, "register_no": e.register_no, "error": e.error} for e in result.errors],
    }


def _read_csv_rows(content: bytes) -> tuple[list[str], list[dict]]:
    import csv as _csv

    text = content.decode("utf-8-sig")
    reader = _csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise HTTPException(status_code=400, detail="CSV file has no header row")
    headers = [_normalize_header(h) for h in reader.fieldnames]
    rows = []
    for raw in reader:
        values = {_normalize_header(k): (v or "").strip() for k, v in raw.items() if k is not None}
        if any(values.values()):
            rows.append(values)
    return headers, rows


def parse_computer_rows(content: bytes, filename: str) -> list[dict]:
    name = (filename or "").lower()
    if name.endswith(".csv"):
        _headers, rows = _read_csv_rows(content)
        return rows
    if name.endswith((".xlsx", ".xls")):
        try:
            wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Could not read this Excel file: {exc}") from exc
        for ws in wb.worksheets:
            if _normalize_header(ws.title) == "computers":
                _headers, rows = _read_sheet_rows(ws)
                wb.close()
                return rows
        # Single-sheet workbook: use the active sheet.
        _headers, rows = _read_sheet_rows(wb.active)
        wb.close()
        return rows
    raise HTTPException(status_code=400, detail="Please upload an .xlsx or .csv computers sheet")


async def upload_computers(db: Session, file: UploadFile, *, actor_id: str) -> dict:
    from app.services import computer_service

    content = file.file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded sheet is empty")
    rows = parse_computer_rows(content, file.filename or "")
    return computer_service.import_computer_rows(db, rows, actor_id=actor_id)


async def upload_workbook(db: Session, file: UploadFile, *, actor_id: str, deactivate_missing: bool) -> dict:
    content = file.file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded sheet is empty")
    name = (file.filename or "").lower()
    summary: dict = {"faculty": None, "students": None, "computers": None}

    if name.endswith(".csv"):
        headers, csv_rows = _read_csv_rows(content)
        if "mac_address" in headers or ("name" in headers and "ip_address" in headers):
            from app.services import computer_service

            summary["computers"] = computer_service.import_computer_rows(db, csv_rows, actor_id=actor_id)
            return summary
        rows = student_service._read_csv(content)  # noqa: SLF001
        summary["students"] = import_student_rows(db, rows, actor_id=actor_id, deactivate_missing=deactivate_missing)
        return summary
    if not name.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Please upload an .xlsx sheet (download the template from the Admin page)")

    try:
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read this Excel file: {exc}") from exc

    processed = False
    for ws in wb.worksheets:
        if _normalize_header(ws.title) == "instructions":
            continue
        headers, rows = _read_sheet_rows(ws)
        header_set = set(headers)
        if "mac_address" in header_set or ("name" in header_set and "ip_address" in header_set):
            from app.services import computer_service

            summary["computers"] = computer_service.import_computer_rows(db, rows, actor_id=actor_id)
            processed = True
        elif FACULTY_HEADERS[0] in header_set and "full_name" in header_set and len(header_set & set(FACULTY_HEADERS)) >= 3 and "register_no" not in header_set:
            summary["faculty"] = import_faculty_rows(db, rows, actor_id=actor_id, deactivate_missing=deactivate_missing)
            processed = True
        elif "register_no" in header_set:
            missing = student_service.REQUIRED_COLUMNS - header_set
            if missing:
                raise HTTPException(status_code=400, detail=f"Students sheet is missing columns: {sorted(missing)}")
            summary["students"] = import_student_rows(db, rows, actor_id=actor_id, deactivate_missing=deactivate_missing)
            processed = True
    wb.close()
    if not processed:
        raise HTTPException(status_code=400, detail="No Faculty or Students sheet found. Please use the downloaded template.")
    _audit(db, actor_id=actor_id, action="admin_sheet_uploaded", details=f"file={Path(file.filename or '').name};deactivate_missing={deactivate_missing}")
    db.commit()
    return summary
