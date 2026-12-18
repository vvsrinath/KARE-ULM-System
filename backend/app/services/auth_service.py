"""Auth and user management services."""

from __future__ import annotations

import math
import secrets
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.foundation import LoginAttempt
from app.models.system import AuditLog
from app.models.user import Role, User
from app.schemas.auth import LoginResponse, UserCreate, UserOut, UserUpdate
from app.security.auth import (
    as_utc,
    authenticate_user,
    create_user_session,
    get_role_name,
    hash_password,
    revoke_token,
    revoke_user_sessions,
    utcnow,
)

ROLE_NAMES = ("admin", "faculty", "student")


def ensure_roles(db: Session) -> None:
    existing = {r.name for r in db.query(Role).all()}
    changed = False
    for name in ROLE_NAMES:
        if name not in existing:
            db.add(Role(name=name, description=f"{name.title()} role"))
            changed = True
    if changed:
        db.commit()


def _role_by_name(db: Session, name: str) -> Role:
    role = db.query(Role).filter(Role.name == name.lower()).first()
    if role is None:
        raise HTTPException(status_code=400, detail=f"Unknown role: {name}")
    return role


def _user_to_out(db: Session, user: User) -> UserOut:
    role_name = get_role_name(db, user.role_id) or "unknown"
    return UserOut(
        id=user.id,
        user_id=user.user_id,
        username=user.username,
        full_name=user.full_name,
        role=role_name,
        is_active=user.is_active,
    )


def _audit(db: Session, *, actor_id: str | None, action: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type="user", entity_id=entity_id, details=details))


def _admin_role(db: Session) -> Role | None:
    return db.query(Role).filter(Role.name == "admin").first()


def _admin_count(db: Session) -> int:
    ensure_roles(db)
    role = _admin_role(db)
    if role is None:
        return 0
    return int(db.query(User).filter(User.role_id == role.id).count())


def _is_last_admin(db: Session, user: User) -> bool:
    role = _admin_role(db)
    return bool(role and user.role_id == role.id and _admin_count(db) <= 1)


def create_user(db: Session, payload: UserCreate, *, actor_id: str | None = None) -> UserOut:
    ensure_roles(db)
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Username already exists")
    role = _role_by_name(db, payload.role)
    if role.name == "admin" and settings.single_admin_mode and _admin_count(db) >= 1:
        raise HTTPException(
            status_code=403,
            detail="Only one administrator account is allowed (the account created during setup). Only the administrator can add faculty and students.",
        )
    user = User(
        user_id=f"usr_{secrets.token_hex(8)}",
        username=payload.username.strip(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=payload.is_active,
    )
    db.add(user)
    db.flush()
    _audit(db, actor_id=actor_id, action="user_created", entity_id=user.user_id, details=f"username={user.username};role={role.name}")
    db.commit()
    db.refresh(user)
    return _user_to_out(db, user)


def list_users(db: Session) -> list[UserOut]:
    ensure_roles(db)
    users = db.query(User).order_by(User.id.asc()).all()
    return [_user_to_out(db, u) for u in users]


def get_user_out(db: Session, user: User) -> UserOut:
    return _user_to_out(db, user)


def update_user(db: Session, user_id: str, payload: UserUpdate, *, actor_id: str | None = None) -> UserOut:
    ensure_roles(db)
    user = db.query(User).filter(User.user_id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    changes: list[str] = []
    revoke_sessions = False
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
        changes.append("full_name")
    if payload.password is not None:
        user.password_hash = hash_password(payload.password)
        changes.append("password")
        revoke_sessions = True
    if payload.role is not None:
        role = _role_by_name(db, payload.role)
        if user.role_id != role.id:
            if _is_last_admin(db, user) and role.name != "admin":
                raise HTTPException(status_code=403, detail="The only administrator account cannot be demoted or deactivated.")
            if role.name == "admin" and settings.single_admin_mode and _admin_count(db) >= 1:
                raise HTTPException(status_code=403, detail="Only one administrator account is allowed (the account created during setup).")
            user.role_id = role.id
            changes.append(f"role={role.name}")
            revoke_sessions = True
    if payload.is_active is not None:
        if user.is_active != payload.is_active:
            if not payload.is_active and _is_last_admin(db, user):
                raise HTTPException(status_code=403, detail="The only administrator account cannot be demoted or deactivated.")
            user.is_active = payload.is_active
            changes.append(f"is_active={payload.is_active}")
            if not payload.is_active:
                revoke_sessions = True
    if revoke_sessions:
        count = revoke_user_sessions(db, user.user_id)
        changes.append(f"sessions_revoked={count}")
    if not changes:
        return _user_to_out(db, user)
    db.add(user)
    _audit(db, actor_id=actor_id, action="user_updated", entity_id=user.user_id, details=",".join(changes))
    db.commit()
    db.refresh(user)
    return _user_to_out(db, user)


def _raise_if_rate_limited(db: Session, key: str, username: str) -> None:
    now = utcnow()
    since = now - timedelta(seconds=settings.login_window_seconds)
    limit = max(settings.login_max_attempts * 20, 100)
    rows = (
        db.query(LoginAttempt)
        .filter(LoginAttempt.username == key, LoginAttempt.success.is_(False))
        .order_by(LoginAttempt.id.desc())
        .limit(limit)
        .all()
    )
    recent = [row for row in rows if as_utc(row.attempted_at) >= since]
    if len(recent) < settings.login_max_attempts:
        return
    latest = max(recent, key=lambda row: as_utc(row.attempted_at))
    unlock_at = as_utc(latest.attempted_at) + timedelta(seconds=settings.login_lockout_seconds)
    if now >= unlock_at:
        return
    retry_after = max(1, math.ceil((unlock_at - now).total_seconds()))
    db.add(
        AuditLog(
            actor_id=username,
            action="login_rate_limited",
            entity_type="user",
            entity_id=None,
            details=f"retry_after_seconds={retry_after}",
        )
    )
    db.commit()
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many failed login attempts. Please wait and try again.",
        headers={"Retry-After": str(retry_after)},
    )


def login(db: Session, *, username: str, password: str, client_ip: str | None = None) -> LoginResponse:
    ensure_roles(db)
    username = username.strip()
    key = username.lower()
    _raise_if_rate_limited(db, key, username)
    user = authenticate_user(db, username, password)
    if user is None:
        # Audit failed attempt without leaking whether user exists.
        db.add(LoginAttempt(username=key, ip_address=client_ip, success=False))
        db.add(AuditLog(actor_id=username, action="login_failed", entity_type="user", entity_id=None, details="invalid credentials"))
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Successful login resets the failed-attempt counter for this username.
    db.query(LoginAttempt).filter(
        LoginAttempt.username == key, LoginAttempt.success.is_(False)
    ).delete(synchronize_session=False)
    role_name = getattr(user, "role_name", None) or get_role_name(db, user.role_id) or "unknown"
    token = create_user_session(db, user)
    _audit(db, actor_id=user.user_id, action="login_success", entity_id=user.user_id, details=f"role={role_name}")
    db.commit()
    out = _user_to_out(db, user)
    return LoginResponse(access_token=token, token_type="bearer", user=out, role=role_name)


def logout(db: Session, *, token: str, user: User) -> dict[str, str]:
    revoked = revoke_token(db, token)
    _audit(
        db,
        actor_id=user.user_id,
        action="logout",
        entity_id=user.user_id,
        details="session revoked" if revoked is not None else "session already inactive",
    )
    db.commit()
    return {"message": "Signed out"}


def change_own_password(db: Session, *, user: User, current_password: str, new_password: str) -> LoginResponse:
    """Change the signed-in user's own password; rotates their session."""
    from app.security.auth import verify_password

    if not verify_password(current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect")
    if get_role_name(db, user.role_id) == "student" and new_password.strip() == user.username:
        raise HTTPException(status_code=400, detail="New password must be different from your registration number.")
    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    db.add(user)
    revoke_user_sessions(db, user.user_id)
    token = create_user_session(db, user)
    _audit(db, actor_id=user.user_id, action="password_changed", entity_id=user.user_id, details="self-service password change")
    db.commit()
    role_name = get_role_name(db, user.role_id) or "unknown"
    return LoginResponse(access_token=token, token_type="bearer", user=_user_to_out(db, user), role=role_name)
