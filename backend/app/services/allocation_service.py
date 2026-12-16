from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.operations import Allocation, Computer, PracticalSession, SessionStudent
from app.models.system import AuditLog
from app.services.session_service import get_session_or_404, get_session_student


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _audit(db: Session, *, actor_id: str | None, action: str, entity_type: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def _ensure_session_active(session: PracticalSession) -> None:
    if session.status != "active":
        raise HTTPException(status_code=409, detail="Allocations can only be managed for an active session")


def _active_allocation_for_computer(db: Session, computer_id: int) -> Allocation | None:
    return db.query(Allocation).filter(Allocation.computer_id == computer_id, Allocation.status == "active").first()


def _active_allocation_for_student(db: Session, session_id: int, student_id: int) -> Allocation | None:
    return (
        db.query(Allocation)
        .filter(Allocation.session_id == session_id, Allocation.student_id == student_id, Allocation.status == "active")
        .first()
    )


def list_allocations(db: Session, session_id: int) -> list[Allocation]:
    get_session_or_404(db, session_id)
    return db.query(Allocation).filter(Allocation.session_id == session_id).order_by(Allocation.id.desc()).all()


def allocate(db: Session, session_id: int, *, mode: str, student_id: int | None, computer_id: int | None, actor_id: str | None = None) -> Allocation:
    session = get_session_or_404(db, session_id)
    _ensure_session_active(session)
    if student_id is None:
        if mode != "auto":
            raise HTTPException(status_code=400, detail="student_id is required")
        candidates = (
            db.query(SessionStudent)
            .filter(SessionStudent.session_id == session_id)
            .order_by(SessionStudent.id.asc())
            .all()
        )
        student_id = next(
            (row.student_id for row in candidates if _active_allocation_for_student(db, session_id, row.student_id) is None),
            None,
        )
        if student_id is None:
            raise HTTPException(status_code=409, detail="No unallocated student is enrolled in this session")
    if get_session_student(db, session_id, student_id) is None:
        raise HTTPException(status_code=400, detail="Student is not enrolled in this session")

    existing = _active_allocation_for_student(db, session_id, student_id)
    if existing is not None:
        return existing

    if mode == "manual":
        if computer_id is None:
            raise HTTPException(status_code=400, detail="computer_id is required for manual allocation")
        computer = db.query(Computer).filter(Computer.id == computer_id).first()
        if computer is None:
            raise HTTPException(status_code=404, detail="Computer not found")
    else:
        computer = (
            db.query(Computer)
            .filter(
                Computer.lab_id == session.lab_id,
                Computer.is_active.is_(True),
                Computer.status == "available",
            )
            .order_by(Computer.id.asc())
            .all()
        )
        computer = next((c for c in computer if _active_allocation_for_computer(db, c.id) is None), None)
        if computer is None:
            raise HTTPException(status_code=409, detail="No available computer for allocation")
        computer_id = computer.id

    # validate selected computer
    computer = db.query(Computer).filter(Computer.id == computer_id).first()
    if computer is None:
        raise HTTPException(status_code=404, detail="Computer not found")
    if computer.lab_id != session.lab_id:
        raise HTTPException(status_code=400, detail="Computer does not belong to the session lab")
    if not computer.is_active or computer.status == "maintenance":
        raise HTTPException(status_code=409, detail="Computer is not available for allocation")
    busy = _active_allocation_for_computer(db, computer.id)
    if busy is not None:
        raise HTTPException(status_code=409, detail=f"Computer is already actively allocated (allocation_id={busy.id})")

    alloc = Allocation(
        session_id=session_id,
        student_id=student_id,
        computer_id=computer.id,
        status="active",
        allocated_at=_now(),
    )
    db.add(alloc)
    # Mark computer as in_use (non-destructive status hint)
    if computer.status == "available":
        computer.status = "in_use"
        db.add(computer)
    _audit(db, actor_id=actor_id, action="allocation_created", entity_type="allocation", entity_id=None, details=f"session_id={session_id};student_id={student_id};computer_id={computer.id};mode={mode}")
    db.commit()
    db.refresh(alloc)
    # Update audit entity_id now that we have it
    _audit(db, actor_id=actor_id, action="allocation_recorded", entity_type="allocation", entity_id=str(alloc.id), details=None)
    db.commit()
    db.refresh(alloc)
    return alloc


def release_allocation(db: Session, allocation_id: int, *, actor_id: str | None = None) -> Allocation:
    alloc = db.query(Allocation).filter(Allocation.id == allocation_id).first()
    if alloc is None:
        raise HTTPException(status_code=404, detail="Allocation not found")
    if alloc.status == "released":
        return alloc
    alloc.status = "released"
    alloc.released_at = _now()
    db.add(alloc)
    computer = db.query(Computer).filter(Computer.id == alloc.computer_id).first()
    if computer is not None and computer.status == "in_use":
        # Only mark available if no other active allocation exists.
        other = (
            db.query(Allocation)
            .filter(Allocation.computer_id == computer.id, Allocation.status == "active", Allocation.id != alloc.id)
            .first()
        )
        if other is None:
            computer.status = "available"
            db.add(computer)
    _audit(db, actor_id=actor_id, action="allocation_released", entity_type="allocation", entity_id=str(alloc.id), details=f"session_id={alloc.session_id}")
    db.commit()
    db.refresh(alloc)
    return alloc


def get_active_allocation_for_student(db: Session, session_id: int, student_id: int) -> Allocation | None:
    return _active_allocation_for_student(db, session_id, student_id)
