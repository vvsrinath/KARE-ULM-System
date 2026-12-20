"""Computer registration helpers + bulk import (manual IP/MAC entry)."""

from __future__ import annotations

import ipaddress
import re

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.operations import Computer
from app.models.system import AuditLog

_MAC_RE = re.compile(r"^(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$|^(?:[0-9A-Fa-f]{2}-){5}[0-9A-Fa-f]{2}$|^[0-9A-Fa-f]{12}$")
ALLOWED_STATUSES = {"available", "offline", "maintenance"}


def normalize_mac(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if not _MAC_RE.match(text):
        raise ValueError(f"Invalid MAC address: {value}")
    digits = re.sub(r"[^0-9A-Fa-f]", "", text).upper()
    return ":".join(digits[i:i + 2] for i in range(0, 12, 2))


def validate_ip(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return str(ipaddress.ip_address(text))
    except ValueError as exc:
        raise ValueError(f"Invalid IP address: {value}") from exc


def _audit(db: Session, *, actor_id: str | None, action: str, entity_id: str | None, details: str | None = None) -> None:
    db.add(AuditLog(actor_id=actor_id, action=action, entity_type="computer", entity_id=entity_id, details=details))


def import_computer_rows(db: Session, rows: list[dict], *, actor_id: str | None = None) -> dict:
    """Upsert computers from sheet rows.

    Matching: MAC address (per lab) first, then lab + name. Provided
    non-empty fields update the existing computer; missing rows are
    never deleted/deactivated by import. Each row uses a savepoint, so
    one bad row never rolls back good rows.
    """
    created = updated = 0
    errors: list[dict] = []

    for idx, row in enumerate(rows, start=2):
        nested = db.begin_nested()
        try:
            name = (row.get("name") or "").strip()
            if not name:
                raise ValueError("name is required")
            lab_id = (row.get("lab_id") or "").strip() or settings.lab_id
            mac = normalize_mac(row.get("mac_address"))
            ip = validate_ip(row.get("ip_address"))
            hostname = (row.get("hostname") or "").strip() or None
            specs = (row.get("specs") or "").strip() or None
            status_raw = (row.get("status") or "").strip().lower()
            status = status_raw or None
            if status is not None and status not in ALLOWED_STATUSES:
                raise ValueError(f"Invalid status '{status_raw}' (use available, offline or maintenance)")

            existing = None
            if mac:
                existing = (
                    db.query(Computer)
                    .filter(Computer.lab_id == lab_id, Computer.mac_address == mac)
                    .first()
                )
            if existing is None:
                existing = (
                    db.query(Computer)
                    .filter(Computer.lab_id == lab_id, Computer.name == name)
                    .first()
                )

            if existing is None:
                computer = Computer(
                    lab_id=lab_id,
                    name=name,
                    hostname=hostname,
                    ip_address=ip,
                    mac_address=mac,
                    status=status or "available",
                    specs=specs,
                    is_active=True,
                )
                db.add(computer)
                db.flush()
                created += 1
                _audit(db, actor_id=actor_id, action="computer_created", entity_id=str(computer.id),
                       details=f"name={name};mac={mac or '-'};ip={ip or '-'};bulk_import")
            else:
                if mac and existing.mac_address != mac:
                    clash = (
                        db.query(Computer)
                        .filter(Computer.lab_id == lab_id, Computer.mac_address == mac, Computer.id != existing.id)
                        .first()
                    )
                    if clash is not None:
                        raise ValueError(f"MAC address already used by computer '{clash.name}'")
                    existing.mac_address = mac
                if ip:
                    existing.ip_address = ip
                if hostname:
                    existing.hostname = hostname
                if specs:
                    existing.specs = specs
                if status:
                    existing.status = status
                existing.name = name
                existing.is_active = True
                db.add(existing)
                db.flush()
                updated += 1
                _audit(db, actor_id=actor_id, action="computer_updated", entity_id=str(existing.id),
                       details=f"name={name};mac={mac or '-'};ip={ip or '-'};bulk_import")
            nested.commit()
        except HTTPException:
            nested.rollback()
            raise
        except Exception as exc:
            nested.rollback()
            errors.append({"row": idx, "error": str(exc)})

    db.commit()
    return {"created": created, "updated": updated, "skipped": len(errors), "errors": errors}
