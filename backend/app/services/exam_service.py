from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.operations import Computer, ExamAllocation, ExamAttendance, ExamRoster, ExamSession
from app.models.system import AuditLog


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _audit(db: Session, *, actor_id: str | None, action: str, entity_type: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def list_exams(db: Session, *, lab_id: str | None = None, status: str | None = None) -> list[ExamSession]:
    q = db.query(ExamSession)
    if lab_id:
        q = q.filter(ExamSession.lab_id == lab_id)
    if status:
        q = q.filter(ExamSession.status == status)
    return q.order_by(ExamSession.id.desc()).all()


def create_exam(db: Session, payload, *, actor_id: str | None = None) -> ExamSession:
    exam = ExamSession(
        lab_id=payload.lab_id,
        title=payload.title.strip(),
        course_code=payload.course_code,
        status="scheduled",
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        notes=payload.notes,
    )
    db.add(exam)
    db.flush()
    _audit(db, actor_id=actor_id, action="exam_created", entity_type="exam_session", entity_id=str(exam.id), details=f"lab_id={exam.lab_id}")
    db.commit()
    db.refresh(exam)
    return exam


def get_exam_or_404(db: Session, exam_id: int) -> ExamSession:
    exam = db.query(ExamSession).filter(ExamSession.id == exam_id).first()
    if exam is None:
        raise HTTPException(status_code=404, detail="Exam session not found")
    return exam


def start_exam(db: Session, exam_id: int, *, actor_id: str | None = None) -> ExamSession:
    exam = get_exam_or_404(db, exam_id)
    if exam.status == "active":
        return exam
    if exam.status in {"completed", "cancelled"}:
        raise HTTPException(status_code=409, detail=f"Cannot start a {exam.status} exam")
    # Exam mode must not disturb normal active sessions; no conflict check against practical sessions.
    exam.status = "active"
    exam.starts_at = exam.starts_at or _now()
    db.add(exam)
    _audit(db, actor_id=actor_id, action="exam_started", entity_type="exam_session", entity_id=str(exam.id), details=f"lab_id={exam.lab_id}")
    db.commit()
    db.refresh(exam)
    return exam


def end_exam(db: Session, exam_id: int, *, actor_id: str | None = None) -> ExamSession:
    exam = get_exam_or_404(db, exam_id)
    if exam.status == "completed":
        return exam
    if exam.status == "cancelled":
        raise HTTPException(status_code=409, detail="Cannot end a cancelled exam")
    now = _now()
    exam.status = "completed"
    exam.ends_at = now
    db.add(exam)
    # Release exam allocations; do not touch normal sessions.
    active_allocs = db.query(ExamAllocation).filter(ExamAllocation.exam_session_id == exam.id, ExamAllocation.status == "active").all()
    for alloc in active_allocs:
        alloc.status = "released"
        alloc.released_at = now
        db.add(alloc)
    _audit(db, actor_id=actor_id, action="exam_ended", entity_type="exam_session", entity_id=str(exam.id), details=f"released_allocations={len(active_allocs)}")
    db.commit()
    db.refresh(exam)
    return exam


def add_roster_entry(db: Session, exam_id: int, *, student_id: int, seat_label: str | None = None, actor_id: str | None = None) -> ExamRoster:
    exam = get_exam_or_404(db, exam_id)
    if exam.status in {"completed", "cancelled"}:
        raise HTTPException(status_code=409, detail="Cannot modify roster for a completed/cancelled exam")
    existing = db.query(ExamRoster).filter(ExamRoster.exam_session_id == exam_id, ExamRoster.student_id == student_id).first()
    if existing is not None:
        if seat_label is not None:
            existing.seat_label = seat_label
            db.add(existing)
            db.commit()
            db.refresh(existing)
        return existing
    row = ExamRoster(exam_session_id=exam_id, student_id=student_id, seat_label=seat_label)
    db.add(row)
    _audit(db, actor_id=actor_id, action="exam_roster_added", entity_type="exam_roster", entity_id=f"{exam_id}:{student_id}")
    db.commit()
    db.refresh(row)
    return row


def list_roster(db: Session, exam_id: int) -> list[ExamRoster]:
    get_exam_or_404(db, exam_id)
    return db.query(ExamRoster).filter(ExamRoster.exam_session_id == exam_id).order_by(ExamRoster.id.asc()).all()


def _active_exam_alloc_for_computer(db: Session, computer_id: int) -> ExamAllocation | None:
    return db.query(ExamAllocation).filter(ExamAllocation.computer_id == computer_id, ExamAllocation.status == "active").first()


def _active_exam_alloc_for_student(db: Session, exam_id: int, student_id: int) -> ExamAllocation | None:
    return db.query(ExamAllocation).filter(ExamAllocation.exam_session_id == exam_id, ExamAllocation.student_id == student_id, ExamAllocation.status == "active").first()


def allocate_exam(db: Session, exam_id: int, *, mode: str, student_id: int | None, computer_id: int | None, actor_id: str | None = None) -> ExamAllocation:
    exam = get_exam_or_404(db, exam_id)
    if exam.status != "active":
        raise HTTPException(status_code=409, detail="Exam allocations can only be managed for an active exam")
    if student_id is None:
        if mode != "auto":
            raise HTTPException(status_code=400, detail="student_id is required")
        roster_rows = (
            db.query(ExamRoster)
            .filter(ExamRoster.exam_session_id == exam_id)
            .order_by(ExamRoster.id.asc())
            .all()
        )
        student_id = next(
            (row.student_id for row in roster_rows if _active_exam_alloc_for_student(db, exam_id, row.student_id) is None),
            None,
        )
        if student_id is None:
            raise HTTPException(status_code=409, detail="No unallocated student is in the exam roster")
    roster = db.query(ExamRoster).filter(ExamRoster.exam_session_id == exam_id, ExamRoster.student_id == student_id).first()
    if roster is None:
        raise HTTPException(status_code=400, detail="Student is not in exam roster")

    existing = _active_exam_alloc_for_student(db, exam_id, student_id)
    if existing is not None:
        return existing

    if mode == "manual":
        if computer_id is None:
            raise HTTPException(status_code=400, detail="computer_id is required for manual allocation")
        computer = db.query(Computer).filter(Computer.id == computer_id).first()
        if computer is None:
            raise HTTPException(status_code=404, detail="Computer not found")
    else:
        candidates = (
            db.query(Computer)
            .filter(Computer.lab_id == exam.lab_id, Computer.is_active.is_(True), Computer.status == "available")
            .order_by(Computer.id.asc())
            .all()
        )
        computer = next((c for c in candidates if _active_exam_alloc_for_computer(db, c.id) is None), None)
        if computer is None:
            raise HTTPException(status_code=409, detail="No available computer for exam allocation")
        computer_id = computer.id

    computer = db.query(Computer).filter(Computer.id == computer_id).first()
    if computer is None:
        raise HTTPException(status_code=404, detail="Computer not found")
    if computer.lab_id != exam.lab_id:
        raise HTTPException(status_code=400, detail="Computer does not belong to the exam lab")
    if not computer.is_active or computer.status == "maintenance":
        raise HTTPException(status_code=409, detail="Computer is not available for exam allocation")
    busy = _active_exam_alloc_for_computer(db, computer.id)
    if busy is not None:
        raise HTTPException(status_code=409, detail=f"Computer is already actively allocated for an exam (allocation_id={busy.id})")

    alloc = ExamAllocation(exam_session_id=exam_id, student_id=student_id, computer_id=computer.id, status="active", allocated_at=_now())
    db.add(alloc)
    if computer.status == "available":
        computer.status = "in_use"
        db.add(computer)
    _audit(db, actor_id=actor_id, action="exam_allocation_created", entity_type="exam_allocation", entity_id=None, details=f"exam_id={exam_id};student_id={student_id};computer_id={computer.id}")
    db.commit()
    db.refresh(alloc)
    return alloc


def list_exam_allocations(db: Session, exam_id: int) -> list[ExamAllocation]:
    get_exam_or_404(db, exam_id)
    return db.query(ExamAllocation).filter(ExamAllocation.exam_session_id == exam_id).order_by(ExamAllocation.id.desc()).all()


def mark_exam_attendance(
    db: Session,
    *,
    exam_id: int,
    student_id: int,
    status: str = "present",
    source: str = "manual",
    computer_id: int | None = None,
    device_id: str | None = None,
    notes: str | None = None,
    actor_id: str | None = None,
) -> ExamAttendance:
    exam = get_exam_or_404(db, exam_id)
    if exam.status != "active":
        raise HTTPException(status_code=409, detail="Exam attendance can only be marked for an active exam")
    roster = db.query(ExamRoster).filter(ExamRoster.exam_session_id == exam_id, ExamRoster.student_id == student_id).first()
    if roster is None:
        raise HTTPException(status_code=400, detail="Student is not in exam roster")
    if status.lower() == "present":
        alloc = _active_exam_alloc_for_student(db, exam_id, student_id)
        if alloc is None:
            raise HTTPException(status_code=409, detail="Student has no active exam allocation")
        if computer_id is not None and computer_id != alloc.computer_id:
            raise HTTPException(status_code=400, detail="computer_id does not match exam allocation")
        computer_id = alloc.computer_id
    event = ExamAttendance(
        exam_session_id=exam_id,
        student_id=student_id,
        computer_id=computer_id,
        device_id=device_id,
        status=status.lower(),
        source=source,
        marked_at=_now(),
        notes=notes,
    )
    db.add(event)
    _audit(db, actor_id=actor_id, action="exam_attendance_marked", entity_type="exam_attendance", entity_id=None, details=f"exam_id={exam_id};student_id={student_id};status={status}")
    db.commit()
    db.refresh(event)
    return event


def list_exam_attendance(db: Session, exam_id: int) -> list[ExamAttendance]:
    get_exam_or_404(db, exam_id)
    return db.query(ExamAttendance).filter(ExamAttendance.exam_session_id == exam_id).order_by(ExamAttendance.id.desc()).all()
