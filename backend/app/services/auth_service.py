"""Auth and user management services."""

from __future__ import annotations

import secrets
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.system import AuditLog
from app.models.user import Role, User
from app.schemas.auth import LoginResponse, UserCreate, UserOut, UserUpdate
from app.security.auth import authenticate_user, create_access_token, get_role_name, hash_password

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


def create_user(db: Session, payload: UserCreate, *, actor_id: str | None = None) -> UserOut:
    ensure_roles(db)
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=409, detail="Username already exists")
    role = _role_by_name(db, payload.role)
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
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
        changes.append("full_name")
    if payload.password is not None:
        user.password_hash = hash_password(payload.password)
        changes.append("password")
    if payload.role is not None:
        role = _role_by_name(db, payload.role)
        user.role_id = role.id
        changes.append(f"role={role.name}")
    if payload.is_active is not None:
        user.is_active = payload.is_active
        changes.append(f"is_active={payload.is_active}")
    if not changes:
        return _user_to_out(db, user)
    db.add(user)
    _audit(db, actor_id=actor_id, action="user_updated", entity_id=user.user_id, details=",".join(changes))
    db.commit()
    db.refresh(user)
    return _user_to_out(db, user)


def login(db: Session, *, username: str, password: str) -> LoginResponse:
    ensure_roles(db)
    user = authenticate_user(db, username, password)
    if user is None:
        # Audit failed attempt without leaking whether user exists.
        db.add(AuditLog(actor_id=username, action="login_failed", entity_type="user", entity_id=None, details="invalid credentials"))
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    role_name = getattr(user, "role_name", None) or get_role_name(db, user.role_id) or "unknown"
    token = create_access_token({"sub": user.user_id, "role": role_name})
    _audit(db, actor_id=user.user_id, action="login_success", entity_id=user.user_id, details=f"role={role_name}")
    db.commit()
    out = _user_to_out(db, user)
    return LoginResponse(access_token=token, token_type="bearer", user=out, role=role_name)
