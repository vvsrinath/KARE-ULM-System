from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.device import StudentDevice
from app.models.operations import (
    Allocation,
    Computer,
    ComputerMaintenance,
    ExamAllocation,
    ExamAttendance,
    ExamRoster,
    ExamSession,
    PracticalSession,
)
from app.models.system import AuditLog
from app.schemas.operations import (
    AllocationOut,
    AllocateRequest,
    AttendanceCreate,
    AttendanceOut,
    ComputerCreate,
    ComputerOut,
    ComputerUpdate,
    ExamAllocateRequest,
    ExamAllocationOut,
    ExamAttendanceCreate,
    ExamAttendanceOut,
    ExamRosterCreate,
    ExamRosterOut,
    ExamSessionCreate,
    ExamSessionOut,
    MaintenanceCreate,
    MaintenanceOut,
    MaintenanceResolve,
    MonitoringOverview,
    PracticalSessionCreate,
    PracticalSessionOut,
    SessionGenerateRequest,
    SessionStudentCreate,
    SessionStudentOut,
)
from app.security.auth import require_roles
from app.services import (
    allocation_service,
    attendance_service,
    exam_service,
    maintenance_service,
    session_service,
)

router = APIRouter(prefix="/api/operations", tags=["operations"])

_OPERATOR = require_roles("admin", "faculty")


def _items(rows, schema) -> dict:
    return {"items": [schema.model_validate(row).model_dump() for row in rows]}


def _audit(db: Session, *, actor_id: str | None, action: str, entity_type: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


# ---------------------------------------------------------------- computers
@router.get("/computers")
def list_computers(
    lab_id: str | None = None,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    query = db.query(Computer)
    if lab_id:
        query = query.filter(Computer.lab_id == lab_id)
    return _items(query.order_by(Computer.id.asc()).all(), ComputerOut)


@router.post("/computers", response_model=ComputerOut, status_code=201)
def create_computer(
    payload: ComputerCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> ComputerOut:
    lab_id = payload.lab_id.strip() or settings.lab_id
    if db.query(Computer).filter(Computer.lab_id == lab_id, Computer.name == payload.name.strip()).first():
        raise HTTPException(status_code=409, detail="A computer with this name already exists in the lab")
    if payload.mac_address:
        clash = db.query(Computer).filter(Computer.lab_id == lab_id, Computer.mac_address == payload.mac_address).first()
        if clash is not None:
            raise HTTPException(status_code=409, detail=f"A computer with this MAC address already exists in the lab ({clash.name})")
    computer = Computer(
        lab_id=lab_id,
        name=payload.name.strip(),
        hostname=payload.hostname,
        ip_address=payload.ip_address,
        mac_address=payload.mac_address,
        status=payload.status or "available",
        specs=payload.specs,
        is_active=True,
    )
    db.add(computer)
    db.flush()
    _audit(db, actor_id=current_user.user_id, action="computer_created", entity_type="computer", entity_id=str(computer.id), details=f"name={computer.name}")
    db.commit()
    db.refresh(computer)
    return ComputerOut.model_validate(computer)


@router.patch("/computers/{computer_id}", response_model=ComputerOut)
def update_computer(
    computer_id: int,
    payload: ComputerUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> ComputerOut:
    computer = db.get(Computer, computer_id)
    if computer is None:
        raise HTTPException(status_code=404, detail="Computer not found")
    data = payload.model_dump(exclude_unset=True)
    if data.get("mac_address"):
        clash = (
            db.query(Computer)
            .filter(
                Computer.lab_id == computer.lab_id,
                Computer.mac_address == data["mac_address"],
                Computer.id != computer.id,
            )
            .first()
        )
        if clash is not None:
            raise HTTPException(status_code=409, detail=f"A computer with this MAC address already exists in the lab ({clash.name})")
    for key, value in data.items():
        setattr(computer, key, value)
    db.add(computer)
    _audit(
        db,
        actor_id=current_user.user_id,
        action="computer_updated",
        entity_type="computer",
        entity_id=str(computer.id),
        details=",".join(data.keys()),
    )
    db.commit()
    db.refresh(computer)
    return ComputerOut.model_validate(computer)


# ---------------------------------------------------------------- practical sessions
@router.get("/sessions")
def list_sessions(
    lab_id: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    rows = session_service.list_sessions(db, lab_id=lab_id, status=status)
    return _items(rows, PracticalSessionOut)


@router.post("/sessions", response_model=PracticalSessionOut, status_code=201)
def create_session(
    payload: PracticalSessionCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> PracticalSessionOut:
    if not payload.lab_id.strip():
        payload.lab_id = settings.lab_id
    session = session_service.create_session(db, payload, actor_id=current_user.user_id)
    return PracticalSessionOut.model_validate(session)


@router.post("/sessions/generate")
def generate_sessions(
    payload: SessionGenerateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> dict:
    return session_service.generate_from_timetable(
        db,
        date_from=payload.date_from,
        date_to=payload.date_to,
        lab_id=payload.lab_id,
        actor_id=current_user.user_id,
    )


@router.post("/sessions/{session_id}/start", response_model=PracticalSessionOut)
def start_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> PracticalSessionOut:
    return PracticalSessionOut.model_validate(
        session_service.start_session(db, session_id, actor_id=current_user.user_id)
    )


@router.post("/sessions/{session_id}/complete", response_model=PracticalSessionOut)
def complete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> PracticalSessionOut:
    return PracticalSessionOut.model_validate(
        session_service.complete_session(db, session_id, actor_id=current_user.user_id)
    )


@router.get("/sessions/{session_id}/students")
def list_session_students(
    session_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    return _items(session_service.list_session_students(db, session_id), SessionStudentOut)


@router.post("/sessions/{session_id}/students", response_model=SessionStudentOut, status_code=201)
def add_session_student(
    session_id: int,
    payload: SessionStudentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> SessionStudentOut:
    row = session_service.add_session_student(
        db, session_id, payload.student_id, actor_id=current_user.user_id
    )
    return SessionStudentOut.model_validate(row)


@router.get("/sessions/{session_id}/allocations")
def list_session_allocations(
    session_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    return _items(allocation_service.list_allocations(db, session_id), AllocationOut)


@router.post("/sessions/{session_id}/allocate", response_model=AllocationOut, status_code=201)
def allocate_pc(
    session_id: int,
    payload: AllocateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> AllocationOut:
    allocation = allocation_service.allocate(
        db,
        session_id,
        mode=payload.mode,
        student_id=payload.student_id,
        computer_id=payload.computer_id,
        actor_id=current_user.user_id,
    )
    return AllocationOut.model_validate(allocation)


@router.post("/allocations/{allocation_id}/release", response_model=AllocationOut)
def release_allocation(
    allocation_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> AllocationOut:
    return AllocationOut.model_validate(
        allocation_service.release_allocation(db, allocation_id, actor_id=current_user.user_id)
    )


# ---------------------------------------------------------------- attendance
@router.get("/sessions/{session_id}/attendance")
def list_attendance(
    session_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    return _items(attendance_service.list_attendance(db, session_id), AttendanceOut)


@router.post("/attendance", response_model=AttendanceOut, status_code=201)
def mark_attendance(
    payload: AttendanceCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> AttendanceOut:
    event = attendance_service.mark_attendance(
        db,
        session_id=payload.session_id,
        student_id=payload.student_id,
        status=payload.status,
        source=payload.source,
        computer_id=payload.computer_id,
        device_id=payload.device_id,
        notes=payload.notes,
        actor_id=current_user.user_id,
    )
    return AttendanceOut.model_validate(event)


# ---------------------------------------------------------------- exam mode
@router.get("/exams")
def list_exams(
    lab_id: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    return _items(exam_service.list_exams(db, lab_id=lab_id, status=status), ExamSessionOut)


@router.post("/exams", response_model=ExamSessionOut, status_code=201)
def create_exam(
    payload: ExamSessionCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> ExamSessionOut:
    if not payload.lab_id.strip():
        payload.lab_id = settings.lab_id
    exam = exam_service.create_exam(db, payload, actor_id=current_user.user_id)
    return ExamSessionOut.model_validate(exam)


@router.post("/exams/{exam_id}/start", response_model=ExamSessionOut)
def start_exam(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> ExamSessionOut:
    return ExamSessionOut.model_validate(exam_service.start_exam(db, exam_id, actor_id=current_user.user_id))


@router.post("/exams/{exam_id}/end", response_model=ExamSessionOut)
def end_exam(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> ExamSessionOut:
    return ExamSessionOut.model_validate(exam_service.end_exam(db, exam_id, actor_id=current_user.user_id))


@router.get("/exams/{exam_id}/roster")
def list_exam_roster(
    exam_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    return _items(exam_service.list_roster(db, exam_id), ExamRosterOut)


@router.post("/exams/{exam_id}/roster", response_model=ExamRosterOut, status_code=201)
def add_exam_roster(
    exam_id: int,
    payload: ExamRosterCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> ExamRosterOut:
    row = exam_service.add_roster_entry(
        db,
        exam_id,
        student_id=payload.student_id,
        seat_label=payload.seat_label,
        actor_id=current_user.user_id,
    )
    return ExamRosterOut.model_validate(row)


@router.get("/exams/{exam_id}/allocations")
def list_exam_allocations(
    exam_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    return _items(exam_service.list_exam_allocations(db, exam_id), ExamAllocationOut)


@router.post("/exams/{exam_id}/allocate", response_model=ExamAllocationOut, status_code=201)
def allocate_exam_pc(
    exam_id: int,
    payload: ExamAllocateRequest,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> ExamAllocationOut:
    allocation = exam_service.allocate_exam(
        db,
        exam_id,
        mode=payload.mode,
        student_id=payload.student_id,
        computer_id=payload.computer_id,
        actor_id=current_user.user_id,
    )
    return ExamAllocationOut.model_validate(allocation)


@router.get("/exams/{exam_id}/attendance")
def list_exam_attendance(
    exam_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    return _items(exam_service.list_exam_attendance(db, exam_id), ExamAttendanceOut)


@router.post("/exams/{exam_id}/attendance", response_model=ExamAttendanceOut, status_code=201)
def mark_exam_attendance(
    exam_id: int,
    payload: ExamAttendanceCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> ExamAttendanceOut:
    event = exam_service.mark_exam_attendance(
        db,
        exam_id=exam_id,
        student_id=payload.student_id,
        status=payload.status,
        source=payload.source,
        computer_id=payload.computer_id,
        device_id=payload.device_id,
        notes=payload.notes,
        actor_id=current_user.user_id,
    )
    return ExamAttendanceOut.model_validate(event)


# ---------------------------------------------------------------- maintenance
@router.get("/maintenance")
def list_maintenance(
    status: str | None = None,
    computer_id: int | None = None,
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> dict:
    return _items(
        maintenance_service.list_maintenance(db, status=status, computer_id=computer_id),
        MaintenanceOut,
    )


@router.post("/maintenance", response_model=MaintenanceOut, status_code=201)
def create_maintenance(
    payload: MaintenanceCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> MaintenanceOut:
    return MaintenanceOut.model_validate(
        maintenance_service.create_maintenance(db, payload, actor_id=current_user.user_id)
    )


@router.post("/maintenance/{maintenance_id}/resolve", response_model=MaintenanceOut)
def resolve_maintenance(
    maintenance_id: int,
    payload: MaintenanceResolve,
    db: Session = Depends(get_db),
    current_user=Depends(_OPERATOR),
) -> MaintenanceOut:
    return MaintenanceOut.model_validate(
        maintenance_service.resolve_maintenance(
            db,
            maintenance_id,
            resolution_notes=payload.resolution_notes,
            actor_id=current_user.user_id,
        )
    )


# ---------------------------------------------------------------- monitoring
def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


@router.get("/monitoring/overview", response_model=MonitoringOverview)
def monitoring_overview(
    db: Session = Depends(get_db),
    _current_user=Depends(_OPERATOR),
) -> MonitoringOverview:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=settings.heartbeat_timeout_seconds)
    devices = (
        db.query(StudentDevice)
        .filter(StudentDevice.lab_id == settings.lab_id)
        .all()
    )
    online = sum(1 for d in devices if (_aware(d.last_seen_at) or now - timedelta(days=1)) >= cutoff)
    total_devices = len(devices)
    pending = sum(1 for d in devices if d.status not in {"approved", "revoked"})
    computers = db.query(Computer).filter(Computer.lab_id == settings.lab_id).all()
    active_sessions = (
        db.query(PracticalSession)
        .filter(
            PracticalSession.lab_id == settings.lab_id,
            PracticalSession.status == "active",
            PracticalSession.exam_mode.is_(False),
        )
        .count()
    )
    active_allocations = db.query(Allocation).filter(Allocation.status == "active").count()
    active_exams = (
        db.query(ExamSession)
        .filter(ExamSession.lab_id == settings.lab_id, ExamSession.status == "active")
        .count()
    )
    return MonitoringOverview(
        lab_id=settings.lab_id,
        total_devices=total_devices,
        online_devices=online,
        active_sessions=active_sessions,
        active_allocations=active_allocations,
        active_exam_sessions=active_exams,
        computers_total=len(computers),
        computers_in_maintenance=sum(1 for c in computers if c.status == "maintenance"),
        generated_at=now,
        total_computers=len(computers),
        online=online,
        offline=max(0, len(computers) - online),
        pending_devices=pending,
    )
