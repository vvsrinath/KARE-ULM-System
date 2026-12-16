from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.device import StudentDevice
from app.models.operations import Allocation, AttendanceEvent, Computer, PracticalSession
from app.schemas.operations import (
    ClientAllocationInfo,
    ClientAttendanceInfo,
    ClientAttendanceResponse,
    ClientMeSessionResponse,
    ClientSessionInfo,
)
from app.services.attendance_service import mark_attendance


def _get_enrolled_device(db: Session, device_id: str) -> StudentDevice:
    device = (
        db.query(StudentDevice)
        .filter(StudentDevice.device_id == device_id, StudentDevice.lab_id == settings.lab_id)
        .first()
    )
    if device is None:
        raise HTTPException(status_code=401, detail="Device is not enrolled")
    if device.status == "revoked":
        raise HTTPException(status_code=403, detail="This device was revoked. Contact the lab faculty.")
    if device.status != "approved":
        raise HTTPException(status_code=403, detail="Device is not approved")
    return device


def _resolve_student_for_device(db: Session, *, session_id: int, device_id: str) -> int | None:
    # 1) explicit device-linked attendance in this session
    prior = (
        db.query(AttendanceEvent)
        .filter(AttendanceEvent.session_id == session_id, AttendanceEvent.device_id == device_id)
        .order_by(AttendanceEvent.id.desc())
        .first()
    )
    if prior is not None:
        return prior.student_id

    # 2) unambiguous single active allocation in session
    allocs = db.query(Allocation).filter(Allocation.session_id == session_id, Allocation.status == "active").all()
    if len(allocs) == 1:
        return allocs[0].student_id
    return None


def get_me_session(db: Session, *, device_id: str, student_id: int | None = None) -> ClientMeSessionResponse:
    device = _get_enrolled_device(db, device_id)

    session = (
        db.query(PracticalSession)
        .filter(
            PracticalSession.lab_id == device.lab_id,
            PracticalSession.status == "active",
            PracticalSession.exam_mode.is_(False),
        )
        .order_by(PracticalSession.id.desc())
        .first()
    )
    if session is None:
        return ClientMeSessionResponse(device_id=device_id, session=None, allocation=None, attendance=None)

    session_info = ClientSessionInfo(
        id=session.id,
        title=session.title,
        status=session.status,
        starts_at=session.starts_at,
        ends_at=session.ends_at,
        exam_mode=session.exam_mode,
    )

    student_id = student_id if student_id is not None else _resolve_student_for_device(db, session_id=session.id, device_id=device_id)
    if student_id is None:
        return ClientMeSessionResponse(device_id=device_id, session=session_info, allocation=None, attendance=None)

    alloc = (
        db.query(Allocation)
        .filter(Allocation.session_id == session.id, Allocation.student_id == student_id, Allocation.status == "active")
        .order_by(Allocation.id.desc())
        .first()
    )
    alloc_info = None
    if alloc is not None:
        computer = db.query(Computer).filter(Computer.id == alloc.computer_id).first()
        alloc_info = ClientAllocationInfo(
            id=alloc.id,
            computer_id=alloc.computer_id,
            computer_name=computer.name if computer else f"PC-{alloc.computer_id}",
            status=alloc.status,
        )

    att = (
        db.query(AttendanceEvent)
        .filter(AttendanceEvent.session_id == session.id, AttendanceEvent.student_id == student_id)
        .order_by(AttendanceEvent.id.desc())
        .first()
    )
    att_info = None
    if att is not None:
        att_info = ClientAttendanceInfo(id=att.id, status=att.status, marked_at=att.marked_at)

    return ClientMeSessionResponse(device_id=device_id, session=session_info, allocation=alloc_info, attendance=att_info)


def mark_client_attendance(db: Session, *, device_id: str, session_id: int, status: str, student_id: int | None = None) -> ClientAttendanceResponse:
    device = _get_enrolled_device(db, device_id)

    session = db.query(PracticalSession).filter(PracticalSession.id == session_id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.lab_id != device.lab_id:
        raise HTTPException(status_code=403, detail="Device is not enrolled for this lab session")
    if session.status != "active":
        raise HTTPException(status_code=409, detail="Attendance can only be marked for an active session")

    resolved_student_id = student_id if student_id is not None else _resolve_student_for_device(db, session_id=session_id, device_id=device_id)
    if resolved_student_id is None:
        raise HTTPException(status_code=409, detail="Cannot determine student allocation for this device; contact faculty")
    student_id = resolved_student_id

    event = mark_attendance(
        db,
        session_id=session_id,
        student_id=student_id,
        status=status,
        source="client",
        device_id=device_id,
        notes=None,
        actor_id=device_id,
    )
    return ClientAttendanceResponse(id=event.id, status=event.status, message="Attendance recorded")
