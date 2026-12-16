"""Create or update the first local KARE ULM administrator account.

Run from the backend folder:

    python bootstrap_admin.py

No default credentials are embedded. The password is read interactively with
``getpass`` (or supplied through environment variables for automated setup).
"""

from __future__ import annotations

import argparse
import getpass
import os
import secrets
import sys

from app.database.seed import ensure_default_lab
from app.database.session import Base, SessionLocal, engine
from app.models.user import User
from app.security.auth import hash_password, revoke_user_sessions
from app.services import auth_service


def create_or_update_admin(
    db,
    *,
    username: str,
    password: str,
    full_name: str = "Laboratory Administrator",
) -> User:
    username = username.strip()
    if len(username) < 3:
        raise ValueError("Username must be at least 3 characters")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")
    auth_service.ensure_roles(db)
    role = auth_service._role_by_name(db, "admin")  # noqa: SLF001 - shared local bootstrap
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        user = User(
            user_id=f"usr_{secrets.token_hex(8)}",
            username=username,
            full_name=full_name.strip() or "Laboratory Administrator",
            password_hash=hash_password(password),
            role_id=role.id,
            is_active=True,
        )
        db.add(user)
    else:
        user.full_name = full_name.strip() or user.full_name
        user.password_hash = hash_password(password)
        user.role_id = role.id
        user.is_active = True
        db.add(user)
        revoke_user_sessions(db, user.user_id)
    db.commit()
    db.refresh(user)
    return user


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Bootstrap a local KARE ULM administrator")
    parser.add_argument("--username", help="Admin username (prompted if omitted)")
    parser.add_argument("--full-name", help="Admin display name")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    Base.metadata.create_all(bind=engine)

    username = (args.username or os.environ.get("KARE_ULM_ADMIN_USERNAME") or "").strip()
    password = os.environ.get("KARE_ULM_ADMIN_PASSWORD", "")
    full_name = (
        args.full_name
        or os.environ.get("KARE_ULM_ADMIN_FULL_NAME")
        or "Laboratory Administrator"
    )

    interactive = sys.stdin.isatty()
    if not username:
        if not interactive:
            print("ERROR: provide --username or KARE_ULM_ADMIN_USERNAME", file=sys.stderr)
            return 2
        username = input("Admin username: ").strip()
    if not password:
        if not interactive:
            print("ERROR: provide KARE_ULM_ADMIN_PASSWORD for non-interactive setup", file=sys.stderr)
            return 2
        password = getpass.getpass("Admin password (min 8 characters): ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("ERROR: passwords do not match", file=sys.stderr)
            return 2

    if interactive and not (args.full_name or os.environ.get("KARE_ULM_ADMIN_FULL_NAME")):
        supplied = input("Admin full name [Laboratory Administrator]: ").strip()
        if supplied:
            full_name = supplied

    with SessionLocal() as db:
        ensure_default_lab(db)
        try:
            user = create_or_update_admin(
                db,
                username=username,
                password=password,
                full_name=full_name,
            )
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
    print(f"KARE ULM administrator ready: username={user.username} (user_id={user.user_id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
