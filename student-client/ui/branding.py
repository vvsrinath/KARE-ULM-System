"""Shared branding for the future PySide6 student client.

The KARE logo lives at ``ui/assets/kare-logo.png``. The student client is not
implemented yet; this module keeps the official naming consistent when it is.
"""
from pathlib import Path

INSTITUTION_NAME = "Kalasalingam Academy of Research and Education (KARE)"
FORMER_INSTITUTION_NAME = "formerly Kalasalingam University (KLU)"
SYSTEM_NAME = "University Lab Monitoring and Management System (ULM)"
SHORT_NAME = "KARE ULM"
FULL_NAME = f"{INSTITUTION_NAME}, {FORMER_INSTITUTION_NAME} - {SYSTEM_NAME}"

LOGO_PATH = Path(__file__).resolve().parent / "assets" / "kare-logo.png"


def window_title(lab_id: str | None = None) -> str:
    lab_suffix = f" | {lab_id}" if lab_id else ""
    return f"{SHORT_NAME} - {SYSTEM_NAME}{lab_suffix}"
