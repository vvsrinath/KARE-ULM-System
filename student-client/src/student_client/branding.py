from pathlib import Path

INSTITUTION_NAME = "Kalasalingam Academy of Research and Education (KARE)"
FORMER_INSTITUTION_NAME = "formerly Kalasalingam University (KLU)"
SYSTEM_NAME = "University Lab Monitoring and Management System (ULM)"
SHORT_NAME = "KARE ULM"
FULL_NAME = f"{INSTITUTION_NAME}, {FORMER_INSTITUTION_NAME} - {SYSTEM_NAME}"
OWNER = "Srinath Vatchavari Venkateshan"
DEVELOPER = OWNER
CREATOR = OWNER
EMAIL = "vvsrinath0@gmail.com"
KLU_EMAIL = "9926009061@klu.ac.in"
FOOTER_NAME = "Srinath V V"
LINKEDIN_URL = "https://www.linkedin.com/in/srinath-v-a26b372b7/"
PORTFOLIO_URL = "https://srinathvatchavarivenkateshan.netlify.app/"
COPYRIGHT_YEAR = 2026
LOGO_PATH = Path(__file__).resolve().parent / "ui" / "assets" / "kare-logo.png"


def window_title(lab_id: str | None = None) -> str:
    lab_suffix = f" | {lab_id}" if lab_id else ""
    return f"{SHORT_NAME} - {SYSTEM_NAME}{lab_suffix}"
