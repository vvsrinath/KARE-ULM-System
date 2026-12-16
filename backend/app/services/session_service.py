from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.operations import Allocation, AttendanceEvent, PracticalSession, SessionStudent
from app.models.system import AuditLog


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
