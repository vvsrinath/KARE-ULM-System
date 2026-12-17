from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.security.auth import require_roles
from app.services import tls_service

router = APIRouter(prefix="/api/v1/tls", tags=["v1-tls"])


@router.get("/status")
def tls_status(
    db: Session = Depends(get_db),
    _current_user=Depends(require_roles("admin", "faculty")),
) -> dict:
    return tls_service.tls_status(db)


@router.post("/enable")
def enable_tls(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> dict:
    return tls_service.enable_tls(db, actor_id=current_user.user_id)


@router.post("/disable")
def disable_tls(
    db: Session = Depends(get_db),
    current_user=Depends(require_roles("admin")),
) -> dict:
    return tls_service.disable_tls(db, actor_id=current_user.user_id)


@router.get("/certificate")
def download_certificate(
    _current_user=Depends(require_roles("admin")),
) -> Response:
    cert_path, _key_path = tls_service.cert_paths()
    if not cert_path.exists():
        raise HTTPException(status_code=404, detail="No TLS certificate generated yet. Enable TLS first.")
    return Response(
        content=cert_path.read_bytes(),
        media_type="application/x-pem-file",
        headers={"Content-Disposition": 'attachment; filename="kare-ulm-server.crt"'},
    )
