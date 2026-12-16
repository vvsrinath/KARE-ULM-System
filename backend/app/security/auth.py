"""Authentication and RBAC helpers.

Uses stdlib-only primitives:
- Password hashing: PBKDF2-HMAC-SHA256 with per-password random salt.
- Tokens: compact HMAC-SHA256 signed JSON payload (JWT-like), secret from settings.

No hardcoded credentials or secrets.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.models.user import Role, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

_PBKDF2_ALGO = "sha256"
_PBKDF2_ITERATIONS = 200_000
_PBKDF2_SALT_BYTES = 16


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("Password must not be empty")
    salt = secrets.token_bytes(_PBKDF2_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(_PBKDF2_ALGO, password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return (
        f"pbkdf2_{_PBKDF2_ALGO}${_PBKDF2_ITERATIONS}$"
        f"{_b64url_encode(salt)}${_b64url_encode(digest)}"
    )


def verify_password(password: str, stored: str) -> bool:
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


def _sign(message: bytes) -> str:
    secret = settings.secret_key.encode("utf-8")
    sig = hmac.new(secret, message, hashlib.sha256).digest()
    return _b64url_encode(sig)


def create_access_token(data: dict[str, Any], expires_minutes: int | None = None) -> str:
    payload = dict(data)
    minutes = settings.access_token_expire_minutes if expires_minutes is None else expires_minutes
    payload["exp"] = int(time.time()) + minutes * 60
    payload["iat"] = int(time.time())
    body = _b64url_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    sig = _sign(body.encode("ascii"))
    return f"{body}.{sig}"


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        body, sig = token.rsplit(".", 1)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc
    expected = _sign(body.encode("ascii"))
    if not hmac.compare_digest(sig, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token signature")
    try:
        payload = json.loads(_b64url_decode(body))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload") from exc
    exp = payload.get("exp")
    if not isinstance(exp, int) or int(time.time()) > exp:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    return payload


def get_user_by_user_id(db: Session, user_id: str) -> User | None:
    return db.query(User).filter(User.user_id == user_id).first()


def get_role_name(db: Session, role_id: int) -> str | None:
    role = db.query(Role).filter(Role.id == role_id).first()
    return role.name if role else None


def authenticate_token(db: Session, token: str) -> User:
    payload = decode_access_token(token)
    user_id = payload.get("sub")
    if not isinstance(user_id, str) or not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")
    user = get_user_by_user_id(db, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    # Attach role_name for convenience (non-persistent attribute).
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
    user.role_name = get_role_name(db, user.role_id)  # type: ignore[attr-defined]
    return user
