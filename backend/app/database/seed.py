"""Default lab row and core lookup seeding for local installations.

No credentials, student data, or lab IPs are seeded here.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.lab import Lab


def ensure_default_lab(db: Session) -> Lab:
    lab = db.query(Lab).filter(Lab.lab_id == settings.lab_id).first()
    if lab is None:
        lab = Lab(
            lab_id=settings.lab_id,
            name=settings.lab_name,
            location=None,
            is_active=True,
        )
        db.add(lab)
        db.commit()
        db.refresh(lab)
    return lab
