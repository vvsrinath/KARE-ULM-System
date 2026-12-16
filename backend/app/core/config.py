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


settings = Settings()
