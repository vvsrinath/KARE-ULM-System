"""Student credential login (registration number + password).

Students sign in on an approved lab PC with their registration number.
The first password is the registration number itself (weak by design of
the specification, therefore rate-limited and forced to change at first
login). Each student record is linked to a ``student`` user account whose
username is the registration number; accounts are provisioned on student
import (or lazily at first login) and kept in sync by the importer.

One active session per student: a new sign-in revokes the student's
previous sessions (duplicate-login protection).
"""

from __future__ import annotations

import secrets

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.academic import Student
from app.models.device import StudentDevice
from app.models.foundation import AuthSession
from app.models.user import User
from app.security.auth import (
    create_user_session,
    get_role_name,
    hash_password,
    revoke_user_sessions,
    token_hash,
    utcnow,
    verify_password,
)
from app.services import auth_service


def find_student(db: Session, register_no: str) -> Student | None:
    value = (register_no or "").strip()
    if not value:
        return None
    student = db.query(Student).filter(Student.register_no == value).first()
    if student is None:
        student = (
            db.query(Student)
            .filter(func.lower(Student.register_no) == value.lower())
            .first()
        )
    return student


def ensure_linked_user(db: Session, student: Student, *, commit: bool = True) -> User:
    """Create/sync the login account linked to this student record."""
    auth_service.ensure_roles(db)
    user = db.query(User).filter(User.username == student.register_no).first()
    if user is None:
        user = User(
            user_id=f"usr_{secrets.token_hex(8)}",
            username=student.register_no,
            full_name=student.full_name,
            password_hash=hash_password(student.register_no),
            role_id=auth_service._role_by_name(db, "student").id,  # noqa: SLF001
            is_active=bool(student.is_active),
            must_change_password=True,
        )
        db.add(user)
        db.flush()
    else:
        if user.full_name != student.full_name:
            user.full_name = student.full_name
        if bool(user.is_active) != bool(student.is_active):
            user.is_active = bool(student.is_active)
        db.add(user)
        db.flush()
    if commit:
        db.commit()
        db.refresh(user)
    return user


def _approved_device(db: Session, device_id: str) -> StudentDevice:
    device = (
        db.query(StudentDevice)
        .filter(StudentDevice.device_id == device_id, StudentDevice.lab_id == settings.lab_id)
        .first()
    )
    if device is None or device.status != "approved":
        raise HTTPException(
            status_code=403,
            detail="This PC is not approved for student sign-in. Ask faculty to approve this computer first.",
        )
    return device


def login_student(
    db: Session,
    *,
    register_no: str,
    password: str,
    device_id: str,
    client_ip: str | None = None,
) -> dict:
    _approved_device(db, device_id)
    register_no = (register_no or "").strip()
    student = find_student(db, register_no)
    username = student.register_no if student else register_no
    if student is not None:
        ensure_linked_user(db, student)

    # Rate-limited, audited login through the shared auth service. Unknown
    # registration numbers get the same generic 401 after rate limiting.
    response = auth_service.login(db, username=username, password=password, client_ip=client_ip)

    user = db.query(User).filter(User.user_id == response.user.user_id).first()
    assert user is not None
    if get_role_name(db, user.role_id) != "student":
        raise HTTPException(status_code=403, detail="This account cannot use student sign-in.")

    # Single active student session: revoke any earlier sessions.
    others = (
        db.query(AuthSession)
        .filter(
            AuthSession.user_id == user.user_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.token_hash != token_hash(response.access_token),
        )
        .all()
    )
    # Single active student session: revoke any earlier sessions only.
    revoked_any = False
    for session in others:
        session.revoked_at = utcnow()
        db.add(session)
        revoked_any = True
    db.commit()

    return {
        "access_token": response.access_token,
        "token_type": "bearer",
        "role": "student",
        "register_no": username,
        "full_name": user.full_name,
        "must_change_password": bool(user.must_change_password),
        "previous_session_revoked": revoked_any,
    }


def change_student_password(
    db: Session, *, user: User, current_password: str, new_password: str
) -> dict:
    if get_role_name(db, user.role_id) != "student":
        raise HTTPException(status_code=403, detail="Only student accounts can use this.")
    if len(new_password) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters.")
    if new_password.strip() == user.username:
        raise HTTPException(status_code=400, detail="New password must be different from your registration number.")
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(status_code=401, detail="Current password is incorrect")
    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    db.add(user)
    revoke_user_sessions(db, user.user_id)
    token = create_user_session(db, user)
    db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "student",
        "register_no": user.username,
        "full_name": user.full_name,
        "must_change_password": False,
        "previous_session_revoked": False,
    }


def student_me(db: Session, *, user: User) -> dict:
    if get_role_name(db, user.role_id) != "student":
        raise HTTPException(status_code=403, detail="Only student accounts can use this.")
    student = find_student(db, user.username)
    return {
        "register_no": user.username,
        "full_name": student.full_name if student else user.full_name,
        "must_change_password": bool(user.must_change_password),
        "is_active": bool(user.is_active),
    }
