from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.branding import (
    FORMER_INSTITUTION_NAME,
    FULL_NAME,
    INSTITUTION_NAME,
    SERVICE_NAME,
    SHORT_NAME,
    SYSTEM_NAME,
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Official KARE / former KLU / ULM branding
    app_name: str = FULL_NAME
    institution_name: str = INSTITUTION_NAME
    former_institution_name: str = FORMER_INSTITUTION_NAME
    system_name: str = SYSTEM_NAME
    short_name: str = SHORT_NAME
    service_name: str = SERVICE_NAME

    # Student client settings
    student_enrollment_code: str = ""
    client_poll_interval_seconds: int = 15

    app_env: str = "development"
    lab_id: str = "lab-01"
    lab_name: str = "Computer Laboratory"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    database_url: str = "sqlite:///./kare_ulm.db"
    secret_key: str = "change-this-in-production-use-a-long-random-secret"
    access_token_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    backup_dir: str = "./backups"
    heartbeat_timeout_seconds: int = 45
    product_version: str = "0.1.0"
    # Semester lifecycle: each build serves one 6-calendar-month semester.
    # PRODUCT_BUILD_ID is stamped into each semester build by the vendor
    # packaging script (e.g. 2026-S2). Empty = use product_version and start
    # the 6-month window on first run of this database.
    product_build_id: str = ""
    semester_duration_months: int = 6
    semester_start_at: str = ""
    semester_expires_at: str = ""
    archive_dir: str = "./semester_archives"
    auto_archive_on_expiry: bool = True
    dashboard_dir: str = ""
    # Vendor offline licensing: base64 Ed25519 public key (raw 32 bytes).
    # Empty = licence import disabled (semester-build expiry still applies).
    licence_public_key: str = ""
    licence_grace_days: int = 0
    # Local TLS (optional): when enabled, the packaged launcher serves
    # HTTPS with the generated certificate in tls_dir.
    tls_enabled: bool = False
    tls_dir: str = "./certs"
    lab_server_hostname: str = ""
    # When true (packaged lab installs), only one administrator account may
    # exist: the account created during first-time setup.
    single_admin_mode: bool = False
    login_max_attempts: int = 5
    login_window_seconds: int = 900
    login_lockout_seconds: int = 900

    @property
    def enrollment_code_required(self) -> bool:
        return bool(self.student_enrollment_code.strip())

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def backup_path(self) -> Path:
        p = Path(self.backup_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def effective_build_id(self) -> str:
        return (self.product_build_id or "").strip() or self.product_version

    @property
    def archive_path(self) -> Path:
        return Path(self.archive_dir)


settings = Settings()
