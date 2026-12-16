"""Installation identity and application settings services (Phase 1 foundation)."""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core import branding
from app.models.foundation import ApplicationSetting, InstallationRecord

SCHEMA_VERSION = "0006_semester_lifecycle"

DEFAULT_SETTINGS: dict[str, Any] = {
    "university_name": branding.INSTITUTION_NAME,
    "former_university_name": branding.FORMER_INSTITUTION_NAME,
    "system_name": branding.SYSTEM_NAME,
    "timezone": "Asia/Kolkata",
    "heartbeat_interval_seconds": 15,
    "offline_threshold_seconds": 45,
    "semester_duration_months": 6,
    "renewal_grace_days": 0,
    "renewal_warning_days": 30,
}


def ensure_installation(db: Session) -> InstallationRecord:
    """Create the persistent installation identity and default settings once."""
    record = db.query(InstallationRecord).order_by(InstallationRecord.id.asc()).first()
    if record is None:
        record = InstallationRecord(
            installation_id=f"inst_{uuid.uuid4().hex}",
            lab_id=settings.lab_id,
            product_version=settings.product_version,
            schema_version=SCHEMA_VERSION,
        )
        db.add(record)
        db.flush()
    else:
        if record.product_version != settings.product_version:
            record.product_version = settings.product_version
        if record.schema_version != SCHEMA_VERSION:
            record.schema_version = SCHEMA_VERSION

    existing_keys = {row.key for row in db.query(ApplicationSetting).all()}
    for key, value in DEFAULT_SETTINGS.items():
        if key not in existing_keys:
            db.add(ApplicationSetting(key=key, value_json=json.dumps(value)))
    db.commit()
    db.refresh(record)
    return record


def get_installation(db: Session) -> InstallationRecord:
    record = db.query(InstallationRecord).order_by(InstallationRecord.id.asc()).first()
    if record is None:
        record = ensure_installation(db)
    return record


def _decode(value_json: str) -> Any:
    try:
        return json.loads(value_json)
    except json.JSONDecodeError:
        return value_json


def list_settings(db: Session) -> dict[str, Any]:
    rows = db.query(ApplicationSetting).order_by(ApplicationSetting.key.asc()).all()
    return {row.key: _decode(row.value_json) for row in rows}


def get_setting(db: Session, key: str, default: Any = None) -> Any:
    row = db.query(ApplicationSetting).filter(ApplicationSetting.key == key).first()
    if row is None:
        return default
    return _decode(row.value_json)


def set_setting(db: Session, key: str, value: Any, *, updated_by: str | None = None) -> ApplicationSetting:
    row = db.query(ApplicationSetting).filter(ApplicationSetting.key == key).first()
    encoded = json.dumps(value)
    if row is None:
        row = ApplicationSetting(key=key, value_json=encoded, updated_by=updated_by)
        db.add(row)
    else:
        row.value_json = encoded
        row.updated_by = updated_by
        db.add(row)
    db.commit()
    db.refresh(row)
    return row
