from fastapi import APIRouter

from app.api.v1.admin_ops import router as admin_ops_router
from app.api.v1.admin_sheets import router as admin_sheets_router
from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.installation import router as installation_router
from app.api.v1.licence import router as licence_router
from app.api.v1.semester import router as semester_router
from app.api.v1.setup import router as setup_router
from app.api.v1.tls import router as tls_router
from app.api.v1.student_auth import router as student_auth_router

router = APIRouter()
router.include_router(health_router)
router.include_router(auth_router)
router.include_router(installation_router)
router.include_router(semester_router)
router.include_router(admin_sheets_router)
router.include_router(admin_ops_router)
router.include_router(student_auth_router)
router.include_router(licence_router)
router.include_router(setup_router)
router.include_router(tls_router)
