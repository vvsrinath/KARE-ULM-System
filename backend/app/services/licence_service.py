"""Signed offline licence (.ulic) verification and import.

The backend stores only the vendor Ed25519 public key. A licence file
is canonical JSON payload + Ed25519 signature; import verifies the
signature, installation/lab binding, validity window and computer
limit, then supersedes the previous active licence. Suspend/revoke
files lock student work again immediately.
"""

from __future__ import annotations

import base64
import json
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.device import StudentDevice
from app.models.foundation import LicenceRecord
from app.models.operations import Computer
from app.models.system import AuditLog
from app.security.auth import as_utc, utcnow
from app.services import settings_service
from app.services.semester_service import parse_datetime


def canonical_bytes(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def configured_public_key(db: Session | None = None) -> str:
    """DB setting (set by first-run wizard) wins over the env var."""
    if db is not None:
        stored = settings_service.get_setting(db, "licence_public_key")
        if isinstance(stored, str) and stored.strip():
            return stored.strip()
    return (settings.licence_public_key or "").strip()


def public_key_configured(db: Session | None = None) -> bool:
    return bool(configured_public_key(db))


def verify_envelope(envelope: dict, public_b64: str | None = None) -> dict:
    """Verify Ed25519 signature with the configured public key; return payload."""
    public_b64 = (public_b64 or "").strip() or (settings.licence_public_key or "").strip()
    if not public_b64:
        raise HTTPException(
            status_code=503,
            detail="Vendor licence public key is not configured on this server (LICENCE_PUBLIC_KEY).",
        )
    if envelope.get("algorithm") != "Ed25519":
        raise HTTPException(status_code=400, detail="Unsupported licence algorithm (expected Ed25519)")
    payload = envelope.get("payload")
    signature_b64 = envelope.get("signature")
    if not isinstance(payload, dict) or not signature_b64:
        raise HTTPException(status_code=400, detail="Licence file is missing payload or signature")
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.exceptions import InvalidSignature

        public_key = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_b64, validate=True))
        signature = base64.b64decode(signature_b64, validate=True)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Licence public key or signature is malformed") from exc
    try:
        public_key.verify(signature, canonical_bytes(payload))
    except InvalidSignature as exc:
        raise HTTPException(status_code=400, detail="Licence signature verification failed (file tampered or wrong vendor key)") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Licence signature verification failed") from exc
    return payload


def _approved_computer_count(db: Session) -> int:
    devices = (
        db.query(StudentDevice)
        .filter(StudentDevice.lab_id == settings.lab_id, StudentDevice.status == "approved")
        .count()
    )
    computers = (
        db.query(Computer)
        .filter(Computer.lab_id == settings.lab_id, Computer.is_active.is_(True))
        .count()
    )
    return max(int(devices), int(computers))


def _latest_record(db: Session, status: str | None = None) -> LicenceRecord | None:
    q = db.query(LicenceRecord)
    if status:
        q = q.filter(LicenceRecord.status == status)
    return q.order_by(LicenceRecord.id.desc()).first()


def effective_licence(db: Session, *, now: datetime) -> dict:
    """Current licence state at instant ``now`` (grace period included)."""
    record = _latest_record(db, status="active")
    grace = timedelta(days=max(0, int(settings.licence_grace_days or 0)))
    if record is None:
        # A suspended/revoked record is the latest word.
        latest = _latest_record(db)
        status = latest.status if latest and latest.status in {"suspended", "revoked"} else "none"
        return {
            "status": status,
            "valid": False,
            "licence_id": latest.licence_id if latest else None,
            "expires_at": as_utc(latest.expires_at).isoformat() if latest else None,
            "grace_days": int(settings.licence_grace_days or 0),
        }
    expires = as_utc(record.expires_at)
    starts = as_utc(record.starts_at)
    valid = starts <= now <= expires + grace
    return {
        "status": "active" if valid else ("pending" if now < starts else "expired"),
        "valid": valid,
        "licence_id": record.licence_id,
        "expires_at": expires.isoformat(),
        "grace_days": int(settings.licence_grace_days or 0),
    }


def import_licence(db: Session, content: bytes, *, actor_id: str | None) -> dict:
    try:
        envelope = json.loads(content.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Licence file is not valid JSON") from exc
    if not isinstance(envelope, dict):
        raise HTTPException(status_code=400, detail="Licence file must be a JSON envelope")

    payload = verify_envelope(envelope, configured_public_key(db))
    signature_b64 = str(envelope.get("signature") or "")

    installation = settings_service.get_installation(db)
    kind = str(payload.get("kind") or "issue").strip().lower()
    if kind not in {"issue", "renew", "suspend", "revoke"}:
        raise HTTPException(status_code=400, detail=f"Unknown licence kind: {kind}")
    if str(payload.get("installation_id") or "") != installation.installation_id:
        raise HTTPException(status_code=409, detail="Licence is for a different installation. Import the licence issued for this lab PC.")
    if str(payload.get("lab_id") or "") != settings.lab_id:
        raise HTTPException(status_code=409, detail="Licence lab_id does not match this lab.")

    issued = parse_datetime(str(payload.get("issued_at") or "")) or parse_datetime(str(payload.get("starts_at") or ""))
    starts = parse_datetime(str(payload.get("starts_at") or ""))
    expires = parse_datetime(str(payload.get("expires_at") or ""))
    if issued is None or starts is None or expires is None:
        raise HTTPException(status_code=400, detail="Licence payload has invalid dates")
    licence_id = str(payload.get("license_id") or payload.get("licence_id") or "").strip()
    if not licence_id:
        raise HTTPException(status_code=400, detail="Licence payload is missing license_id")

    max_computers = int(payload.get("max_computers") or 0)
    now = utcnow()
    grace = timedelta(days=max(0, int(settings.licence_grace_days or 0)))

    if kind in {"issue", "renew"}:
        if expires <= starts:
            raise HTTPException(status_code=400, detail="Licence expires_at must be after starts_at")
        if now > expires + grace:
            raise HTTPException(status_code=400, detail="Licence has already expired (including grace days); request a renewed licence.")
        if max_computers > 0:
            approved = _approved_computer_count(db)
            if approved > max_computers:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"This licence allows {max_computers} computers but {approved} are currently approved/active. "
                        "Revoke or deactivate the excess computers first, or request a licence with a higher limit."
                    ),
                )

    # Supersede / suspend the currently active licence.
    current = _latest_record(db, status="active")
    status_by_kind = {"issue": "active", "renew": "active", "suspend": "suspended", "revoke": "revoked"}
    new_status = status_by_kind[kind]
    if current is not None:
        current.status = "superseded" if kind in {"issue", "renew"} else new_status
        db.add(current)

    record = LicenceRecord(
        licence_id=licence_id,
        kind=kind,
        installation_id=installation.installation_id,
        lab_id=settings.lab_id,
        status=new_status,
        issued_at=issued,
        starts_at=starts,
        expires_at=expires,
        max_computers=max_computers,
        features_json=json.dumps(payload.get("features") or []),
        supersedes_licence_id=str(payload.get("supersedes_licence_id") or "") or (current.licence_id if current else None),
        payload_json=json.dumps(payload, sort_keys=True, ensure_ascii=False),
        signature=signature_b64,
        imported_by=actor_id,
    )
    db.add(record)
    db.add(
        AuditLog(
            actor_id=actor_id,
            action="licence_imported",
            entity_type="licence",
            entity_id=licence_id,
            details=f"kind={kind};status={new_status};expires={expires.isoformat()};max_computers={max_computers}",
        )
    )
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"Licence import failed (duplicate licence?): {exc}") from exc
    db.refresh(record)
    return {
        "licence_id": record.licence_id,
        "kind": record.kind,
        "status": record.status,
        "starts_at": as_utc(record.starts_at).isoformat(),
        "expires_at": as_utc(record.expires_at).isoformat(),
        "max_computers": record.max_computers,
        "installation_id": record.installation_id,
    }
