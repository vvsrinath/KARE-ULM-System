"""Strict IST (Asia/Kolkata) time handling for KARE ULM.

Instants are stored in UTC in SQLite (correct, unambiguous), but every
human-facing value — reports, exports, archives, API display strings —
is rendered in IST, and semester calendar arithmetic (6-month cycles)
is computed on IST dates. System/server local time is never used for
display.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    IST = ZoneInfo("Asia/Kolkata")
except ZoneInfoNotFoundError:  # Windows without the tzdata package
    # India Standard Time has no daylight saving: fixed UTC+05:30 is exact.
    IST = timezone(timedelta(hours=5, minutes=30), "IST")
IST_OFFSET = timedelta(hours=5, minutes=30)


def now_ist() -> datetime:
    return datetime.now(IST)


def to_ist(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(IST)


def to_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        value = value.replace(tzinfo=IST)
    return value.astimezone(timezone.utc)


def format_ist_iso(value: datetime | None) -> str:
    """ISO-8601 in IST, e.g. 2026-12-17T13:30:00+05:30 (naive = stored UTC)."""
    converted = to_ist(value)
    return converted.isoformat() if converted else ""


def format_ist(value: datetime | None) -> str:
    converted = to_ist(value)
    return converted.strftime("%d %b %Y, %I:%M %p") if converted else ""
