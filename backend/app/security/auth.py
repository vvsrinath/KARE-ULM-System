"""Authentication and RBAC helpers.

- Password hashing: Argon2id via ``argon2-cffi``; legacy PBKDF2 hashes are
  still verified and transparently upgraded on successful login.
- Sessions: random 256-bit opaque bearer tokens; only their SHA-256 hash is
  stored in ``auth_sessions`` with expiry/revocation (never the raw token).
- RBAC: admin, faculty and student roles; all checks happen server-side.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.foundation import AuthSession
from app.models.user import Role, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

_password_hasher = PasswordHasher()

# Legacy PBKDF2 format is retained only to verify and upgrade old local rows.
_PBKDF2_ALGO = "sha256"
_PBKDF2_SALT_BYTES = 16


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(value: datetime) -> datetime:
    """SQLite drops timezone info; treat stored naive datetimes as UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("Password must not be empty")
    return _password_hasher.hash(password)


def _verify_legacy_pbkdf2(password: str, stored: str) -> bool:
    try:
        scheme, iter_str, salt_b64, digest_b64 = stored.split("$", 3)
        if scheme != f"pbkdf2_{_PBKDF2_ALGO}":
            return False
        iterations = int(iter_str)
        salt = _b64url_decode(salt_b64)
        expected = _b64url_decode(digest_b64)
    except Exception:
        return False
    candidate = hashlib.pbkdf2_hmac(_PBKDF2_ALGO, password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(candidate, expected)


def verify_password(password: str, stored: str) -> bool:
    if not stored:
        return False
    if stored.startswith("$argon2"):
        try:
            return bool(_password_hasher.verify(stored, password))
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False
    if stored.startswith("pbkdf2_"):
        return _verify_legacy_pbkdf2(password, stored)
    return False


def password_needs_rehash(stored: str) -> bool:
    if not stored.startswith("$argon2"):
        return True
    try:
        return bool(_password_hasher.check_needs_rehash(stored))
    except (InvalidHashError, VerificationError):
        return True


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_user_session(db: Session, user: User, *, expires_minutes: int | None = None) -> str:
    """Create a revocable opaque bearer session and return the raw token once."""
    minutes = settings.access_token_expire_minutes if expires_minutes is None else expires_minutes
    raw_token = secrets.token_urlsafe(32)
    session = AuthSession(
        session_id=f"ses_{secrets.token_hex(12)}",
        token_hash=token_hash(raw_token),
        user_id=user.user_id,
        expires_at=utcnow() + timedelta(minutes=minutes),
    )
    db.add(session)
    db.flush()
    return raw_token


def revoke_token(db: Session, token: str) -> AuthSession | None:
    if not token:
        return None
    session = db.query(AuthSession).filter(AuthSession.token_hash == token_hash(token)).first()
    if session is not None and session.revoked_at is None:
        session.revoked_at = utcnow()
        db.add(session)
    return session


def revoke_user_sessions(db: Session, user_id: str) -> int:
    now = utcnow()
    sessions = (
        db.query(AuthSession)
        .filter(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .all()
    )
    for session in sessions:
        session.revoked_at = now
        db.add(session)
    return len(sessions)


def get_user_by_user_id(db: Session, user_id: str) -> User | None:
    return db.query(User).filter(User.user_id == user_id).first()


def get_role_name(db: Session, role_id: int) -> str | None:
    role = db.query(Role).filter(Role.id == role_id).first()
    return role.name if role else None


def authenticate_token(db: Session, token: str) -> User:
    if not token or len(token) > 512:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session")
    session = db.query(AuthSession).filter(AuthSession.token_hash == token_hash(token)).first()
    if session is None or session.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session")
    if as_utc(session.expires_at) <= utcnow():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    user = get_user_by_user_id(db, session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    user.role_name = get_role_name(db, user.role_id)  # type: ignore[attr-defined]
    return user


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    return authenticate_token(db, token)


def require_roles(*roles: str):
    allowed = {r.lower() for r in roles}

    def _dependency(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
        role_name = getattr(current_user, "role_name", None) or get_role_name(db, current_user.role_id)
        if role_name is None or role_name.lower() not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        current_user.role_name = role_name  # type: ignore[attr-defined]
        return current_user

    return _dependency


def authenticate_user(db: Session, username: str, password: str) -> User | None:
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
        db.add(user)
    user.role_name = get_role_name(db, user.role_id)  # type: ignore[attr-defined]
    return user
