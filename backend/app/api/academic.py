from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.academic import (
    AcademicYearCreate,
    AcademicYearOut,
    AcademicYearUpdate,
    ClassSectionCreate,
    ClassSectionOut,
    ClassSectionUpdate,
    DepartmentCreate,
    DepartmentOut,
    DepartmentUpdate,
    FacultyAssignmentCreate,
    FacultyAssignmentOut,
    FacultyAssignmentUpdate,
    ItemsResponse,
    PracticalCreate,
    PracticalOut,
    PracticalUpdate,
    SemesterCreate,
    SemesterOut,
    SemesterRolloverRequest,
    SemesterUpdate,
    SubjectCreate,
    SubjectOut,
    SubjectUpdate,
    TimetableEntryCreate,
    TimetableEntryOut,
    TimetableEntryUpdate,
)
from app.security.auth import require_roles
from app.services import academic_service

router = APIRouter(prefix="/api/academic", tags=["academic"])


def _build_resource_router(
    resource: str,
    *,
    list_fn,
    create_fn,
    update_fn,
    delete_fn,
    create_schema,
    update_schema,
    out_schema,
) -> APIRouter:
    resource_router = APIRouter(prefix=f"/{resource}", tags=["academic"])

    @resource_router.get("", response_model=ItemsResponse)
    def list_items(
        db: Session = Depends(get_db),
        _current_user=Depends(require_roles("admin", "faculty")),
    ) -> ItemsResponse:
        rows = list_fn(db)
        return ItemsResponse(items=[out_schema.model_validate(row).model_dump() for row in rows])

    @resource_router.post("", response_model=out_schema, status_code=201)
    def create_item(
        payload: create_schema,
        db: Session = Depends(get_db),
        current_user=Depends(require_roles("admin")),
    ):
        return out_schema.model_validate(create_fn(db, payload, actor_id=current_user.user_id))

    @resource_router.patch("/{item_id}", response_model=out_schema)
    def update_item(
        item_id: int,
        payload: update_schema,
        db: Session = Depends(get_db),
        current_user=Depends(require_roles("admin")),
    ):
        return out_schema.model_validate(update_fn(db, item_id, payload, actor_id=current_user.user_id))

    @resource_router.delete("/{item_id}")
    def delete_item(
        item_id: int,
        db: Session = Depends(get_db),
        current_user=Depends(require_roles("admin")),
    ) -> dict:
        return delete_fn(db, item_id, actor_id=current_user.user_id)

    return resource_router


router.include_router(
    _build_resource_router(
        "departments",
        list_fn=academic_service.list_departments,
        create_fn=academic_service.create_department,
        update_fn=academic_service.update_department,
        delete_fn=academic_service.delete_department,
        create_schema=DepartmentCreate,
        update_schema=DepartmentUpdate,
        out_schema=DepartmentOut,
    )
)

router.include_router(
    _build_resource_router(
        "academic-years",
        list_fn=academic_service.list_academic_years,
        create_fn=academic_service.create_academic_year,
        update_fn=academic_service.update_academic_year,
        delete_fn=academic_service.delete_academic_year,
        create_schema=AcademicYearCreate,
        update_schema=AcademicYearUpdate,
        out_schema=AcademicYearOut,
    )
)

router.include_router(
    _build_resource_router(
        "semesters",
        list_fn=academic_service.list_semesters,
        create_fn=academic_service.create_semester,
        update_fn=academic_service.update_semester,
        delete_fn=academic_service.delete_semester,
        create_schema=SemesterCreate,
        update_schema=SemesterUpdate,
        out_schema=SemesterOut,
    )
)

router.include_router(
    _build_resource_router(
        "class-sections",
        list_fn=academic_service.list_class_sections,
        create_fn=academic_service.create_class_section,
        update_fn=academic_service.update_class_section,
        delete_fn=academic_service.delete_class_section,
        create_schema=ClassSectionCreate,
        update_schema=ClassSectionUpdate,
        out_schema=ClassSectionOut,
    )
)

router.include_router(
    _build_resource_router(
        "subjects",
        list_fn=academic_service.list_subjects,
        create_fn=academic_service.create_subject,
        update_fn=academic_service.update_subject,
        delete_fn=academic_service.delete_subject,
        create_schema=SubjectCreate,
        update_schema=SubjectUpdate,
        out_schema=SubjectOut,
    )
)

router.include_router(
    _build_resource_router(
        "practicals",
        list_fn=academic_service.list_practicals,
        create_fn=academic_service.create_practical,
        update_fn=academic_service.update_practical,
        delete_fn=academic_service.delete_practical,
        create_schema=PracticalCreate,
        update_schema=PracticalUpdate,
        out_schema=PracticalOut,
    )
)

router.include_router(
    _build_resource_router(
        "faculty-assignments",
        list_fn=academic_service.list_faculty_assignments,
        create_fn=academic_service.create_faculty_assignment,
        update_fn=academic_service.update_faculty_assignment,
        delete_fn=academic_service.delete_faculty_assignment,
        create_schema=FacultyAssignmentCreate,
        update_schema=FacultyAssignmentUpdate,
        out_schema=FacultyAssignmentOut,
    )
)

router.include_router(
    _build_resource_router(
        "timetable",
        list_fn=academic_service.list_timetable,
        create_fn=academic_service.create_timetable_entry,
        update_fn=academic_service.update_timetable_entry,
        delete_fn=academic_service.delete_timetable_entry,
        create_schema=TimetableEntryCreate,
        update_schema=TimetableEntryUpdate,
        out_schema=TimetableEntryOut,
    )
)


@router.get("/timetable/clashes")
def timetable_clashes(
    lab_id: str | None = None,
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> dict:
    clashes = academic_service.find_timetable_clashes(db, lab_id=lab_id)
    return {"clashes": clashes, "count": len(clashes)}


@router.post("/timetable/import")
async def import_timetable(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> dict:
    content = file.file.read()
    return academic_service.import_timetable(
        db, filename=file.filename or "", content=content, actor_id=current_user.user_id
    )


@router.get("/semesters/active", response_model=SemesterOut)
def active_semester(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> SemesterOut:
    semester = academic_service.get_active_semester(db)
    if semester is None:
        raise HTTPException(status_code=404, detail="No active semester")
    return SemesterOut.model_validate(semester)


@router.post("/semesters/{semester_id}/activate", response_model=SemesterOut)
def activate_semester(
    semester_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> SemesterOut:
    semester = academic_service.activate_semester(db, semester_id, actor_id=current_user.user_id)
    return SemesterOut.model_validate(semester)


@router.post("/semesters/rollover")
def rollover_semester(
    payload: SemesterRolloverRequest,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> dict:
    return academic_service.rollover_semester(
        db,
        from_semester_id=payload.from_semester_id,
        to_semester_id=payload.to_semester_id,
        copy_assignments=payload.copy_assignments,
        copy_enrollments=payload.copy_enrollments,
        copy_timetable=payload.copy_timetable,
        actor_id=current_user.user_id,
    )


@router.get("/semesters/{semester_id}/package.xlsx")
def export_semester_package(
    semester_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> Response:
    from app.services import semester_package_service

    content = semester_package_service.export_semester_package(db, semester_id)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="kare-ulm-semester-{semester_id}.xlsx"'
        },
    )


@router.post("/semesters/import-package")
async def import_semester_package(
    file: UploadFile = File(...),
    new_academic_year_name: str | None = Form(default=None),
    new_start_year: int | None = Form(default=None),
    new_end_year: int | None = Form(default=None),
    new_semester_number: int | None = Form(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> dict:
    from app.services import semester_package_service

    content = file.file.read()
    return semester_package_service.import_semester_package(
        db,
        content=content,
        actor_id=current_user.user_id,
        new_academic_year_name=new_academic_year_name,
        new_start_year=new_start_year,
        new_end_year=new_end_year,
        new_semester_number=new_semester_number,
    )
