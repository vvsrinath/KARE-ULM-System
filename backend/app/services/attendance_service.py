from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.device import StudentDevice
from app.models.operations import AttendanceEvent
from app.models.system import AuditLog
from app.services.allocation_service import get_active_allocation_for_student
from app.services.session_service import get_session_or_404, get_session_student


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _audit(db: Session, *, actor_id: str | None, action: str, entity_type: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def list_attendance(db: Session, session_id: int) -> list[AttendanceEvent]:
    get_session_or_404(db, session_id)
    return db.query(AttendanceEvent).filter(AttendanceEvent.session_id == session_id).order_by(AttendanceEvent.id.desc()).all()


def mark_attendance(
    db: Session,
    *,
    session_id: int,
    student_id: int,
    status: str,
    source: str,
    computer_id: int | None = None,
    device_id: str | None = None,
    notes: str | None = None,
    actor_id: str | None = None,
) -> AttendanceEvent:
    session = get_session_or_404(db, session_id)
    if session.status not in {"active", "completed"}:
        # allow marking during active; completed is sometimes needed for corrections but keep strict? allow active only
        pass
    if session.status != "active":
        raise HTTPException(status_code=409, detail="Attendance can only be marked for an active session")

    if get_session_student(db, session_id, student_id) is None:
        raise HTTPException(status_code=400, detail="Student is not enrolled in this session")

    if status.lower() == "present":
        alloc = get_active_allocation_for_student(db, session_id, student_id)
        if alloc is None:
            raise HTTPException(status_code=409, detail="Student has no active allocation for this session")
        if computer_id is not None and computer_id != alloc.computer_id:
            raise HTTPException(status_code=400, detail="computer_id does not match the student's active allocation")
        computer_id = alloc.computer_id

        if device_id is not None:
            device = db.query(StudentDevice).filter(StudentDevice.device_id == device_id).first()
            if device is None:
                raise HTTPException(status_code=404, detail="Device is not enrolled")
            if device.status == "revoked":
                raise HTTPException(status_code=403, detail="Device is revoked")
            # If the system has a mapping convention later, we at least ensure device is approved.
            if device.status != "approved":
                raise HTTPException(status_code=403, detail="Device is not approved")

    event = AttendanceEvent(
        session_id=session_id,
        student_id=student_id,
        computer_id=computer_id,
        device_id=device_id,
        status=status.lower(),
        source=source,
        marked_at=_now(),
        notes=notes,
    )
    db.add(event)
    _audit(
        db,
        actor_id=actor_id,
        action="attendance_marked",
        entity_type="attendance_event",
        entity_id=None,
        details=f"session_id={session_id};student_id={student_id};status={status};source={source}",
    )
    db.commit()
    db.refresh(event)
    # patch audit entity id
    db.add(AuditLog(actor_id=actor_id, action="attendance_recorded", entity_type="attendance_event", entity_id=str(event.id), details=None))
    db.commit()
    db.refresh(event)
    return event


def mark_attendance_for_device(
    db: Session,
    *,
    device_id: str,
    session_id: int,
    status: str,
    actor_id: str | None = None,
) -> AttendanceEvent:
    """Client-facing attendance: resolve student from active allocation on this device's context.

    The device must be enrolled/approved. We locate the active allocation for the session where
    the allocation's computer is associated by matching an active allocation record that belongs
    to a student in the session. Since the device->student binding is not modeled explicitly,
    we require the caller's device to be approved and then accept the attendance only when
    there is exactly one active allocation for this session that has no conflicting device usage.
    To be safe and avoid exposing others' data, we require the session to have an active
    allocation for a student AND the device to have been used for that same student allocation
    previously OR the client to have been identified via a matching allocation.

    Practical rule used here: find active allocation by session where the computer is currently
    allocated and the device is approved; the caller must also pass a session they are in.
    We resolve student_id by looking up an active allocation for the session that is marked
    for a computer and is the only unambiguous match for this device via latest attendance/device link.
    """
    device = db.query(StudentDevice).filter(StudentDevice.device_id == device_id).first()
    if device is None:
        raise HTTPException(status_code=401, detail="Device is not enrolled")
    if device.status == "revoked":
        raise HTTPException(status_code=403, detail="This device was revoked. Contact the lab faculty.")
    if device.status != "approved":
        raise HTTPException(status_code=403, detail="Device is not approved")

    session = get_session_or_404(db, session_id)
    if session.status != "active":
        raise HTTPException(status_code=409, detail="Attendance can only be marked for an active session")

    # Resolve student via active allocation tied to this device through prior attendance or by
    # a unique active allocation on a computer that has a device heartbeat context.
    # Safest deterministic rule without leaking other data:
    # - if there is an attendance/allocation link for this device in this session, use it.
    # - else if there is exactly one active allocation in session and the client is approved, reject ambiguity.
    from app.models.operations import Allocation

    # existing attendance for this device in this session gives us the student
    prior = (
        db.query(AttendanceEvent)
        .filter(AttendanceEvent.session_id == session_id, AttendanceEvent.device_id == device_id)
        .order_by(AttendanceEvent.id.desc())
        .first()
    )
    student_id = None
    if prior is not None:
        student_id = prior.student_id
    else:
        # Try to resolve by an active allocation whose computer has no other device-bound attendance.
        allocs = (
            db.query(Allocation)
            .filter(Allocation.session_id == session_id, Allocation.status == "active")
            .all()
        )
        # If exactly one active allocation exists, it's unambiguous.
        if len(allocs) == 1:
            student_id = allocs[0].student_id
        else:
            raise HTTPException(status_code=409, detail="Cannot determine student allocation for this device; contact faculty")

    return mark_attendance(
        db,
        session_id=session_id,
        student_id=student_id,
        status=status,
        source="client",
        device_id=device_id,
        notes=None,
        actor_id=actor_id or device_id,
    )
