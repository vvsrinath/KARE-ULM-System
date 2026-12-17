"""First-run setup: create the sole administrator on a fresh install."""

from __future__ import annotations

import base64
import secrets

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.system import AuditLog
from app.models.user import Role, User
from app.schemas.auth import LoginResponse
from app.services import auth_service, settings_service


def admin_count(db: Session) -> int:
    ensure = auth_service.ensure_roles
    ensure(db)
    role = db.query(Role).filter(Role.name == "admin").first()
    if role is None:
        return 0
    return int(db.query(User).filter(User.role_id == role.id).count())


def setup_status(db: Session) -> dict:
    return {"initialized": admin_count(db) > 0}


def create_first_admin(
    db: Session,
    *,
    username: str,
    full_name: str,
    password: str,
    licence_public_key: str | None = None,
    client_ip: str | None = None,
) -> LoginResponse:
    """Create the first (and, in single-admin mode, only) administrator.

    Only callable while zero administrator accounts exist.
    """
    username = (username or "").strip()
    full_name = (full_name or "").strip()
    if len(username) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters")
    if len(password or "") < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    if admin_count(db) > 0:
        raise HTTPException(status_code=409, detail="Administrator account already exists. Please sign in.")
    if db.query(User).filter(User.username == username).first() is not None:
        raise HTTPException(status_code=409, detail="Username already exists")

    auth_service.ensure_roles(db)
    role = auth_service._role_by_name(db, "admin")  # noqa: SLF001
    user = User(
        user_id=f"usr_{secrets.token_hex(8)}",
        username=username,
        full_name=full_name or "Administrator",
        password_hash=auth_service.hash_password(password),
        role_id=role.id,
        is_active=True,
        must_change_password=False,
    )
    db.add(user)
    db.flush()

    if licence_public_key and licence_public_key.strip():
        candidate = licence_public_key.strip()
        try:
            raw = base64.b64decode(candidate, validate=True)
        except Exception as exc:
            db.rollback()
            raise HTTPException(status_code=400, detail="Licence public key must be base64 (from the vendor keygen output)") from exc
        if len(raw) != 32:
            db.rollback()
            raise HTTPException(status_code=400, detail="Licence public key must decode to 32 bytes")
        settings_service.set_setting(db, "licence_public_key", candidate, updated_by=user.user_id)

    db.add(
        AuditLog(
            actor_id=user.user_id,
            action="first_admin_created",
            entity_type="user",
            entity_id=user.user_id,
            details=f"username={user.username};full_name={user.full_name}",
        )
    )
    db.commit()
    db.refresh(user)

    # Sign the new administrator straight in.
    return auth_service.login(db, username=username, password=password, client_ip=client_ip)
