from datetime import date, datetime, time, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.time import IST, format_ist_iso, to_utc
from app.models.academic import ClassSection, Subject, TimetableEntry
from app.models.operations import Allocation, AttendanceEvent, PracticalSession, SessionStudent
from app.models.system import AuditLog
from app.security.auth import as_utc


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _audit(db: Session, *, actor_id: str | None, action: str, entity_type: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def list_sessions(db: Session, *, lab_id: str | None = None, status: str | None = None) -> list[PracticalSession]:
    q = db.query(PracticalSession)
    if lab_id:
        q = q.filter(PracticalSession.lab_id == lab_id)
    if status:
        q = q.filter(PracticalSession.status == status)
    return q.order_by(PracticalSession.id.desc()).all()


def create_session(db: Session, payload, *, actor_id: str | None = None) -> PracticalSession:
    session = PracticalSession(
        lab_id=payload.lab_id,
        practical_id=payload.practical_id,
        faculty_id=payload.faculty_id,
        title=payload.title.strip(),
        status="scheduled",
        exam_mode=False,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        notes=payload.notes,
    )
    db.add(session)
    db.flush()
    _audit(db, actor_id=actor_id, action="session_created", entity_type="practical_session", entity_id=str(session.id), details=f"lab_id={session.lab_id}")
    db.commit()
    db.refresh(session)
    return session


def get_session_or_404(db: Session, session_id: int) -> PracticalSession:
    session = db.query(PracticalSession).filter(PracticalSession.id == session_id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


def _active_normal_session(db: Session, lab_id: str, *, exclude_session_id: int | None = None) -> PracticalSession | None:
    q = db.query(PracticalSession).filter(
        PracticalSession.lab_id == lab_id,
        PracticalSession.status == "active",
        PracticalSession.exam_mode.is_(False),
    )
    if exclude_session_id is not None:
        q = q.filter(PracticalSession.id != exclude_session_id)
    return q.first()


def start_session(db: Session, session_id: int, *, actor_id: str | None = None) -> PracticalSession:
    session = get_session_or_404(db, session_id)
    if session.status == "active":
        return session
    if session.status in {"completed", "cancelled"}:
        raise HTTPException(status_code=409, detail=f"Cannot start a {session.status} session")
    conflict = _active_normal_session(db, session.lab_id, exclude_session_id=session.id)
    if conflict is not None:
        raise HTTPException(
            status_code=409,
            detail=f"Another active session already exists for lab {session.lab_id} (session_id={conflict.id})",
        )
    session.status = "active"
    session.starts_at = session.starts_at or _now()
    db.add(session)
    _audit(db, actor_id=actor_id, action="session_started", entity_type="practical_session", entity_id=str(session.id), details=f"lab_id={session.lab_id}")
    db.commit()
    db.refresh(session)
    return session


def complete_session(db: Session, session_id: int, *, actor_id: str | None = None) -> PracticalSession:
    session = get_session_or_404(db, session_id)
    if session.status == "completed":
        return session
    if session.status == "cancelled":
        raise HTTPException(status_code=409, detail="Cannot complete a cancelled session")
    now = _now()
    session.status = "completed"
    session.ends_at = now
    db.add(session)
    # Release active allocations for this session.
    active_allocs = db.query(Allocation).filter(Allocation.session_id == session.id, Allocation.status == "active").all()
    for alloc in active_allocs:
        alloc.status = "released"
        alloc.released_at = now
        db.add(alloc)
    _audit(db, actor_id=actor_id, action="session_completed", entity_type="practical_session", entity_id=str(session.id), details=f"released_allocations={len(active_allocs)}")
    db.commit()
    db.refresh(session)
    return session


def add_session_student(db: Session, session_id: int, student_id: int, *, actor_id: str | None = None) -> SessionStudent:
    session = get_session_or_404(db, session_id)
    if session.status in {"completed", "cancelled"}:
        raise HTTPException(status_code=409, detail="Cannot modify students for a completed/cancelled session")
    existing = (
        db.query(SessionStudent)
        .filter(SessionStudent.session_id == session_id, SessionStudent.student_id == student_id)
        .first()
    )
    if existing is not None:
        return existing
    row = SessionStudent(session_id=session_id, student_id=student_id, status="enrolled")
    db.add(row)
    _audit(db, actor_id=actor_id, action="session_student_added", entity_type="session_student", entity_id=f"{session_id}:{student_id}", details=None)
    db.commit()
    db.refresh(row)
    return row


def list_session_students(db: Session, session_id: int) -> list[SessionStudent]:
    get_session_or_404(db, session_id)
    return db.query(SessionStudent).filter(SessionStudent.session_id == session_id).order_by(SessionStudent.id.asc()).all()


def get_session_student(db: Session, session_id: int, student_id: int) -> SessionStudent | None:
    return (
        db.query(SessionStudent)
        .filter(SessionStudent.session_id == session_id, SessionStudent.student_id == student_id)
        .first()
    )


def _parse_hhmm(value: str) -> time:
    hours, minutes = value.split(":")
    return time(hour=int(hours), minute=int(minutes))


def generate_from_timetable(
    db: Session,
    *,
    date_from: date,
    date_to: date,
    lab_id: str | None = None,
    actor_id: str | None = None,
) -> dict:
    """Create scheduled practical sessions from timetable entries (IST).

    Idempotent: an occurrence with the same lab, practical and start
    instant (and title) is skipped, so re-running a range is safe.
    """
    if date_to < date_from:
        raise HTTPException(status_code=400, detail="date_to must be on or after date_from")
    if (date_to - date_from).days > 366:
        raise HTTPException(status_code=400, detail="Date range too large (max 366 days)")

    lab = (lab_id or "").strip() or settings.lab_id
    entries = db.query(TimetableEntry).filter(TimetableEntry.is_active.is_(True)).order_by(TimetableEntry.id.asc()).all()
    entries = [e for e in entries if not e.lab_id or e.lab_id == lab]

    created: list[int] = []
    skipped = 0
    errors: list[dict] = []
    clashes: list[dict] = []

    current = date_from
    while current <= date_to:
        weekday_entries = [e for e in entries if e.day_of_week == current.weekday()]
        for entry in weekday_entries:
            try:
                start_ist = datetime.combine(current, _parse_hhmm(entry.start_time), tzinfo=IST)
                end_ist = datetime.combine(current, _parse_hhmm(entry.end_time), tzinfo=IST)
                if end_ist <= start_ist:
                    errors.append({"date": current.isoformat(), "timetable_id": entry.id, "error": "end_time must be after start_time"})
                    continue
                subject = db.get(Subject, entry.subject_id)
                section = db.get(ClassSection, entry.class_section_id)
                if subject is None:
                    errors.append({"date": current.isoformat(), "timetable_id": entry.id, "error": "Subject not found"})
                    continue
                title = subject.name
                if section is not None:
                    title = f"{subject.name} ({section.name})"
                start_utc = to_utc(start_ist)
                end_utc = to_utc(end_ist)
                duplicate = any(
                    as_utc(existing.starts_at) == start_utc
                    and existing.practical_id == entry.practical_id
                    and existing.title == title
                    for existing in db.query(PracticalSession).filter(PracticalSession.lab_id == lab).all()
                )
                if duplicate:
                    skipped += 1
                    continue
                # Clash detection: same lab, or same faculty in any lab,
                # overlapping an existing scheduled/active session.
                clash = None
                for existing in (
                    db.query(PracticalSession)
                    .filter(PracticalSession.status.in_(["scheduled", "active"]))
                    .all()
                ):
                    if existing.starts_at is None or existing.ends_at is None:
                        continue
                    overlaps = as_utc(existing.starts_at) < end_utc and start_utc < as_utc(existing.ends_at)
                    if not overlaps:
                        continue
                    same_lab = existing.lab_id == lab
                    same_faculty = entry.faculty_user_id is not None and existing.faculty_id == entry.faculty_user_id
                    if same_lab or same_faculty:
                        clash = existing
                        break
                if clash is not None:
                    clashes.append(
                        {
                            "date": current.isoformat(),
                            "timetable_id": entry.id,
                            "conflicting_session_id": clash.id,
                            "message": (
                                f"Clash with session #{clash.id} '{clash.title}' "
                                f"({format_ist_iso(clash.starts_at)} to {format_ist_iso(clash.ends_at)})"
                            ),
                        }
                    )
                    continue
                session = PracticalSession(
                    lab_id=lab,
                    practical_id=entry.practical_id,
                    faculty_id=entry.faculty_user_id,
                    title=title,
                    status="scheduled",
                    exam_mode=False,
                    starts_at=start_utc,
                    ends_at=end_utc,
                    notes="Generated from timetable",
                )
                db.add(session)
                db.flush()
                created.append(session.id)
            except Exception as exc:  # keep generating other occurrences
                errors.append({"date": current.isoformat(), "timetable_id": entry.id, "error": str(exc)})
        current += timedelta(days=1)

    _audit(
        db,
        actor_id=actor_id,
        action="sessions_generated_from_timetable",
        entity_type="practical_session",
        entity_id=None,
        details=f"from={date_from.isoformat()};to={date_to.isoformat()};lab={lab};created={len(created)};skipped={skipped};errors={len(errors)};clashes={len(clashes)}",
    )
    db.commit()
    return {"created": len(created), "skipped": skipped, "errors": errors, "clashes": clashes, "session_ids": created}
