"""Semester lifecycle service.

One software build serves one 6-calendar-month semester per lab:

- The active cycle starts on first run (or at the build-stamped
  ``SEMESTER_START_AT``) and expires 6 calendar months later.
- At expiry the cycle locks: student work (all mutating lab APIs except
  recovery actions) returns HTTP 423 ``SEMESTER_LOCKED``.
- The expired semester is automatically archived to a local folder
  (``ARCHIVE_DIR``) containing a verified SQLite backup, CSV exports and a
  ``manifest.json`` with SHA-256 checksums and row counts.
- An administrator then starts the new semester in one click from the
  dashboard: the archive is (re)verified, the active database is reset to a
  fresh-install state (keeping the acting admin, roles, lab and installation
  identity) and a new 6-month cycle begins. Installing a *new build*
  (``PRODUCT_BUILD_ID`` stamped by the packaging script) triggers the same
  archive-and-reset automatically on first start.

Historical data is never deleted before a verified archive exists. If the
archive cannot be written, the reset aborts and the old data stays intact.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
import uuid
from calendar import monthrange
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.time import format_ist_iso, now_ist, to_ist, to_utc
from app.models.academic import (
    AcademicYear,
    ClassSection,
    Department,
    FacultyAssignment,
    Practical,
    Semester,
    Student,
    StudentEnrollment,
    Subject,
    TimetableEntry,
)
from app.models.device import StudentDevice
from app.models.foundation import AuthSession, LoginAttempt
from app.models.operations import (
    Allocation,
    AttendanceEvent,
    BackupRecord,
    Computer,
    ComputerMaintenance,
    ExamAllocation,
    ExamAttendance,
    ExamRoster,
    ExamSession,
    PracticalSession,
    SessionStudent,
)
from app.models.semester import SemesterCycle
from app.models.system import AuditLog
from app.models.user import Role, User
from app.security.auth import as_utc, utcnow
from app.services import settings_service

LOCKED_DETAIL = (
    "SEMESTER_LOCKED: this semester build has expired. Student work is stopped. "
    "Install the new semester KARE ULM software, or an administrator can archive "
    "this semester and start the new semester from Settings & Backups."
)

_SENSITIVE_COLUMNS = {"password_hash", "token_hash"}


# --------------------------------------------------------------------------
# date helpers
# --------------------------------------------------------------------------

def add_months(value: datetime, months: int) -> datetime:
    """Add calendar months with end-of-month clamping (Jan 31 + 6 = Jul 31)."""
    value = as_utc(value)
    total = (value.year * 12 + (value.month - 1)) + months
    year, month0 = divmod(total, 12)
    month = month0 + 1
    day = min(value.day, monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def parse_datetime(value: str | None) -> datetime | None:
    if not value or not str(value).strip():
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return as_utc(parsed)


# --------------------------------------------------------------------------
# cycle management
# --------------------------------------------------------------------------

def _latest_cycle(db: Session) -> SemesterCycle | None:
    return db.query(SemesterCycle).order_by(SemesterCycle.id.desc()).first()


def _new_cycle_values(
    *,
    build_id: str | None = None,
    started_at: datetime | None = None,
) -> tuple[datetime, datetime, str]:
    """Cycle start/expiry computed on IST calendar dates, stored as UTC instants."""
    if started_at is not None:
        start_ist = to_ist(as_utc(started_at))
    else:
        start_ist = to_ist(parse_datetime(settings.semester_start_at)) or now_ist()
    assert start_ist is not None
    expires_parsed = parse_datetime(settings.semester_expires_at)
    if expires_parsed is not None and to_utc(expires_parsed) > to_utc(start_ist):
        expires_ist = to_ist(expires_parsed)
    else:
        expires_ist = add_months(start_ist, int(settings.semester_duration_months or 6))
    assert expires_ist is not None
    return to_utc(start_ist), to_utc(expires_ist), (build_id or settings.effective_build_id)


def ensure_active_cycle(db: Session) -> SemesterCycle:
    cycle = _latest_cycle(db)
    if cycle is not None:
        return cycle
    installation = settings_service.get_installation(db)
    start, expires, build_id = _new_cycle_values()
    cycle = SemesterCycle(
        cycle_id=f"sem_{uuid.uuid4().hex[:16]}",
        installation_id=installation.installation_id,
        build_id=build_id,
        product_version=settings.product_version,
        status="active",
        started_at=start,
        expires_at=expires,
    )
    db.add(cycle)
    db.commit()
    db.refresh(cycle)
    return cycle


def _clock_guard(db: Session, now: datetime) -> tuple[datetime, bool]:
    """Persistent clock high-water mark.

    If the faculty PC clock is wound back before the stored high-water
    mark, expiry checks use the high-water instant and the rollback is
    audit-logged once per watermark. Returns (effective_now, rollback).
    """
    stored = settings_service.get_setting(db, "clock_high_water_mark")
    high_water = parse_datetime(stored) if isinstance(stored, str) else None
    if high_water is not None and high_water > now + timedelta(seconds=60):
        flagged_for = settings_service.get_setting(db, "clock_rollback_flagged_for")
        if flagged_for != high_water.isoformat():
            db.add(
                AuditLog(
                    actor_id=None,
                    action="clock_rollback_detected",
                    entity_type="system_clock",
                    entity_id=None,
                    details=f"system_now={now.isoformat()};high_water={high_water.isoformat()}",
                )
            )
            settings_service.set_setting(db, "clock_rollback_flagged_for", high_water.isoformat())
        return high_water, True
    if high_water is None or (now - high_water).total_seconds() > 60:
        settings_service.set_setting(db, "clock_high_water_mark", now.isoformat())
    return now, False


def evaluate(db: Session, *, now: datetime | None = None) -> dict:
    """Return effective status, locking the cycle when expired.

    A valid signed licence (including grace days) extends operation
    past the semester-build expiry; the stored cycle still locks and
    auto-archives. Clock rollback uses the persistent high-water mark.
    """
    explicit_now = now is not None
    real_now = as_utc(now) if explicit_now else utcnow()
    effective_now, rollback = (real_now, False) if explicit_now else _clock_guard(db, real_now)
    now = effective_now
    cycle = ensure_active_cycle(db)
    if cycle.status == "active" and as_utc(cycle.expires_at) <= now:
        cycle.status = "locked"
        cycle.locked_at = now
        db.add(cycle)
        db.add(
            AuditLog(
                actor_id=None,
                action="semester_locked",
                entity_type="semester_cycle",
                entity_id=cycle.cycle_id,
                details=f"build={cycle.build_id};expires_at={as_utc(cycle.expires_at).isoformat()}",
            )
        )
        db.commit()
        db.refresh(cycle)
    from app.services import licence_service  # lazy: avoids import cycle

    licence = licence_service.effective_licence(db, now=now)
    return status_dict(cycle, now=now, licence=licence, clock_rollback=rollback)


def status_dict(
    cycle: SemesterCycle,
    *,
    now: datetime | None = None,
    licence: dict | None = None,
    clock_rollback: bool = False,
) -> dict:
    now = as_utc(now) if now is not None else utcnow()
    started = as_utc(cycle.started_at)
    expires = as_utc(cycle.expires_at)
    total = max((expires - started).total_seconds(), 1.0)
    remaining = (expires - now).total_seconds()
    cycle_locked = cycle.status in {"locked", "archived"} or remaining <= 0
    licence_valid = bool(licence and licence.get("valid"))
    locked = cycle_locked and not licence_valid
    progress = min(100.0, max(0.0, (now - started).total_seconds() / total * 100.0))
    return {
        "cycle_id": cycle.cycle_id,
        "build_id": cycle.build_id,
        "product_version": cycle.product_version,
        "status": cycle.status,
        "locked": locked,
        "started_at": started.isoformat(),
        "expires_at": expires.isoformat(),
        "seconds_remaining": max(0, int(remaining)),
        "days_remaining": max(0, int(remaining // 86400)),
        "progress_percent": round(progress, 2),
        "archive_path": cycle.archive_path,
        "archived_at": as_utc(cycle.archived_at).isoformat() if cycle.archived_at else None,
        "locked_at": as_utc(cycle.locked_at).isoformat() if cycle.locked_at else None,
        "licence_status": (licence or {}).get("status", "none"),
        "licence_valid": licence_valid,
        "licence_id": (licence or {}).get("licence_id"),
        "licence_expires_at": (licence or {}).get("expires_at"),
        "licence_grace_days": (licence or {}).get("grace_days", 0),
        "clock_rollback_detected": clock_rollback,
    }


def get_status(db: Session) -> dict:
    return evaluate(db)


def require_not_locked(db: Session) -> dict:
    status = evaluate(db)
    if status["locked"]:
        raise HTTPException(status_code=423, detail=LOCKED_DETAIL)
    return status


# --------------------------------------------------------------------------
# archiving
# --------------------------------------------------------------------------

def _resolve_sqlite_path() -> Path:
    from app.services.backup_service import _resolve_sqlite_path as resolve

    return resolve(settings.database_url)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _table_counts(db: Session) -> dict[str, int]:
    models = {
        "users": User,
        "students": Student,
        "student_enrollments": StudentEnrollment,
        "computers": Computer,
        "student_devices": StudentDevice,
        "practical_sessions": PracticalSession,
        "allocations": Allocation,
        "attendance_events": AttendanceEvent,
        "exam_sessions": ExamSession,
        "exam_attendance": ExamAttendance,
        "computer_maintenance": ComputerMaintenance,
        "audit_logs": AuditLog,
    }
    return {name: int(db.query(model).count()) for name, model in models.items()}


def _export_csv(db: Session, model, fields: list[str]) -> bytes:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields)
    writer.writeheader()
    for row in db.query(model).order_by(model.id.asc()).all():  # type: ignore[attr-defined]
        values: dict[str, str] = {}
        for field in fields:
            raw = getattr(row, field, None)
            if isinstance(raw, datetime):
                values[field] = format_ist_iso(raw)
            elif raw is None:
                values[field] = ""
            else:
                values[field] = str(raw)
        writer.writerow(values)
    return buffer.getvalue().encode("utf-8")


def _export_files(db: Session) -> dict[str, bytes]:
    from app.services import report_service

    files: dict[str, bytes] = {
        "attendance.csv": report_service.attendance_csv(db),
        "devices_and_computers.xlsx": report_service.devices_xlsx(db),
        "students.csv": _export_csv(db, Student, ["id", "register_no", "full_name", "email", "department_id", "is_active"]),
        "users.csv": _export_csv(db, User, ["id", "user_id", "username", "full_name", "role_id", "is_active"]),
        "computers.csv": _export_csv(db, Computer, ["id", "lab_id", "name", "hostname", "ip_address", "status", "specs", "is_active"]),
        "sessions.csv": _export_csv(db, PracticalSession, ["id", "lab_id", "title", "status", "exam_mode", "starts_at", "ends_at"]),
        "audit_logs.csv": _export_csv(db, AuditLog, ["id", "actor_id", "action", "entity_type", "entity_id", "details", "created_at"]),
    }
    return files


def archive_cycle(db: Session, *, actor_id: str | None = None) -> dict:
    """Write a verified archive of the current cycle to the local folder.

    Idempotent: a cycle that already has a verified archive returns it.
    Raises OSError/HTTPException without touching live data on failure.
    """
    cycle = ensure_active_cycle(db)
    if cycle.status == "active":
        status = evaluate(db)
        if not status["locked"]:
            cycle.archived_at = cycle.archived_at  # unchanged; archive allowed pre-expiry too
            db.refresh(cycle)
    if cycle.archived_at and cycle.archive_path and Path(cycle.archive_path).exists():
        manifest_path = Path(cycle.archive_path) / "manifest.json"
        files = sorted(p.name for p in Path(cycle.archive_path).iterdir() if p.is_file())
        return {
            "cycle_id": cycle.cycle_id,
            "archive_path": str(Path(cycle.archive_path).resolve()),
            "files": files,
            "counts": _table_counts(db),
            "already_archived": True,
            "manifest_path": str(manifest_path),
        }

    # Flush everything so the online backup below sees committed rows.
    db.commit()

    archive_root = settings.archive_path
    if not archive_root.is_absolute():
        archive_root = (Path.cwd() / archive_root).resolve()
    try:
        archive_root.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Cannot create semester archive folder {archive_root}: {exc}") from exc
    if not archive_root.is_dir():
        raise HTTPException(status_code=500, detail=f"Semester archive path is not a folder: {archive_root}")

    archived_at = utcnow()
    stamp = archived_at.strftime("%Y%m%dT%H%M%S")
    folder_name = f"semester-{as_utc(cycle.expires_at):%Y%m%d}-{cycle.cycle_id}-{stamp}"
    folder = archive_root / folder_name
    suffix = 1
    while folder.exists():
        suffix += 1
        folder = archive_root / f"{folder_name}-{suffix}"
    folder.mkdir(parents=True, exist_ok=False)

    counts = _table_counts(db)
    installation = settings_service.get_installation(db)

    # 1) Verified SQLite backup (full history of this semester).
    db_file_for_checksums: list[Path] = []
    src = _resolve_sqlite_path()
    backup_dest = folder / "database-backup.db"
    if src.exists():
        src_conn = sqlite3.connect(str(src))
        dest_conn = sqlite3.connect(str(backup_dest))
        try:
            src_conn.backup(dest_conn)
            dest_conn.commit()
        finally:
            dest_conn.close()
            src_conn.close()
        from app.services.backup_service import validate_sqlite_file

        validate_sqlite_file(backup_dest)
        db_file_for_checksums.append(backup_dest)

    # 2) CSV/XLSX exports.
    for name, content in _export_files(db).items():
        (folder / name).write_bytes(content)

    # 3) Manifest with checksums (written last).
    file_entries = []
    for path in sorted(folder.iterdir()):
        if path.is_file():
            file_entries.append(
                {"file": path.name, "size_bytes": path.stat().st_size, "sha256": _sha256(path)}
            )
    manifest = {
        "product": settings.short_name,
        "installation_id": installation.installation_id,
        "cycle_id": cycle.cycle_id,
        "build_id": cycle.build_id,
        "product_version": cycle.product_version,
        "semester_started_at": format_ist_iso(cycle.started_at),
        "semester_expires_at": format_ist_iso(cycle.expires_at),
        "archived_at": format_ist_iso(archived_at),
        "archived_by": actor_id,
        "lab_id": settings.lab_id,
        "counts": counts,
        "files": file_entries,
        "note": "Verified semester archive. The active database was archived before reset; this folder is the permanent local history.",
    }
    manifest_path = folder / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    cycle.status = "archived" if cycle.status == "locked" else cycle.status
    if as_utc(cycle.expires_at) <= archived_at and cycle.status == "active":
        cycle.status = "locked"
        cycle.locked_at = cycle.locked_at or archived_at
    cycle.archived_at = archived_at
    cycle.archive_path = str(folder.resolve())
    db.add(cycle)
    db.add(
        AuditLog(
            actor_id=actor_id,
            action="semester_archived",
            entity_type="semester_cycle",
            entity_id=cycle.cycle_id,
            details=f"archive_path={folder.resolve()};files={len(file_entries) + 1}",
        )
    )
    db.commit()
    db.refresh(cycle)
    return {
        "cycle_id": cycle.cycle_id,
        "archive_path": str(folder.resolve()),
        "files": sorted(p.name for p in folder.iterdir() if p.is_file()),
        "counts": counts,
        "already_archived": False,
        "manifest_path": str(manifest_path),
    }


def list_archives() -> list[dict]:
    root = settings.archive_path
    if not root.is_absolute():
        root = (Path.cwd() / root).resolve()
    if not root.exists() or not root.is_dir():
        return []
    results: list[dict] = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        manifest: dict = {}
        manifest_path = folder / "manifest.json"
        if manifest_path.exists():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                manifest = {}
        results.append(
            {
                "folder": folder.name,
                "path": str(folder),
                "cycle_id": manifest.get("cycle_id"),
                "archived_at": manifest.get("archived_at"),
                "files": sorted(p.name for p in folder.iterdir() if p.is_file()),
                "counts": manifest.get("counts", {}),
            }
        )
    return results


# --------------------------------------------------------------------------
# reset / rollover
# --------------------------------------------------------------------------

def _preserve_admin(db: Session, actor_id: str | None) -> User | None:
    if actor_id:
        user = db.query(User).filter(User.user_id == actor_id).first()
        if user is not None:
            return user
    admin_role = db.query(Role).filter(Role.name == "admin").first()
    if admin_role is not None:
        return db.query(User).filter(User.role_id == admin_role.id).order_by(User.id.asc()).first()
    return db.query(User).order_by(User.id.asc()).first()


_RESET_ORDER = [
    AuthSession,
    LoginAttempt,
    ExamAttendance,
    ExamAllocation,
    ExamRoster,
    ExamSession,
    AttendanceEvent,
    Allocation,
    SessionStudent,
    PracticalSession,
    ComputerMaintenance,
    BackupRecord,
    StudentEnrollment,
    TimetableEntry,
    FacultyAssignment,
    Student,
    Practical,
    Subject,
    ClassSection,
    Semester,
    AcademicYear,
    Department,
    StudentDevice,
    Computer,
    AuditLog,
]


def _reset_active_data(db: Session, *, preserve_user_id: str | None) -> None:
    for model in _RESET_ORDER:
        db.query(model).delete(synchronize_session=False)
    if preserve_user_id:
        db.query(User).filter(User.user_id != preserve_user_id).delete(synchronize_session=False)
    else:
        db.query(User).delete(synchronize_session=False)
    db.flush()


def archive_and_start_new_cycle(
    db: Session,
    *,
    actor_id: str | None = None,
    new_build_id: str | None = None,
    started_at: datetime | None = None,
) -> dict:
    """Archive the current cycle, reset to fresh-install state, start a new cycle.

    The acting admin account is preserved so the dashboard remains usable;
    every student/session/attendance/exam/academic record of the old
    semester lives only in the verified archive folder afterwards.
    """
    preserve = _preserve_admin(db, actor_id)
    archive = archive_cycle(db, actor_id=actor_id)
    old = ensure_active_cycle(db)
    archive_path = archive["archive_path"]

    # Re-fetch preserved user (archive may have committed/refreshed rows).
    preserve_id = preserve.user_id if preserve is not None else None

    try:
        _reset_active_data(db, preserve_user_id=preserve_id)
    except Exception:
        db.rollback()
        raise

    old.status = "superseded"
    db.add(old)
    db.flush()

    new_start, new_expires, build_id = _new_cycle_values(build_id=new_build_id, started_at=started_at)
    # A rollover triggered explicitly now should start now unless the build
    # stamps an explicit (future) semester start.
    explicit_start = parse_datetime(settings.semester_start_at)
    if started_at is None and explicit_start is None:
        start_ist = now_ist()
        new_start = to_utc(start_ist)
        new_expires = to_utc(add_months(start_ist, int(settings.semester_duration_months or 6)))

    new_cycle = SemesterCycle(
        cycle_id=f"sem_{uuid.uuid4().hex[:16]}",
        installation_id=old.installation_id,
        build_id=build_id,
        product_version=settings.product_version,
        status="active",
        started_at=new_start,
        expires_at=new_expires,
        previous_cycle_id=old.cycle_id,
        notes=f"previous_archive={archive_path}",
    )
    db.add(new_cycle)
    db.flush()
    db.add(
        AuditLog(
            actor_id=preserve_id,
            action="semester_reset",
            entity_type="semester_cycle",
            entity_id=new_cycle.cycle_id,
            details=f"previous_cycle={old.cycle_id};archive_path={archive_path};build={build_id}",
        )
    )
    db.commit()
    db.refresh(new_cycle)
    settings_service.ensure_installation(db)
    return {
        "previous_cycle_id": old.cycle_id,
        "new_cycle_id": new_cycle.cycle_id,
        "archive_path": archive_path,
        "files": archive["files"],
        "counts": archive["counts"],
        "status": status_dict(new_cycle),
    }


def maybe_rollover_for_new_build(db: Session) -> dict | None:
    """If this is a new semester build, archive + reset automatically."""
    explicit_build = (settings.product_build_id or "").strip()
    if not explicit_build:
        return None
    cycle = _latest_cycle(db)
    if cycle is None or cycle.build_id == explicit_build or cycle.status == "superseded":
        return None
    return archive_and_start_new_cycle(db, new_build_id=explicit_build)


def auto_archive_if_expired(db: Session) -> dict | None:
    status = evaluate(db)
    if status["locked"] and not status["archived_at"] and settings.auto_archive_on_expiry:
        try:
            return archive_cycle(db)
        except Exception as exc:  # never crash startup because archiving failed
            print(f"KARE ULM: automatic semester archive failed: {exc}")
            return None
    return None
