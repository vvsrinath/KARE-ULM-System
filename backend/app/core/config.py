from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "UniLab Access"
    app_env: str = "development"
    lab_id: str = "lab-01"
    lab_name: str = "Computer Laboratory"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    database_url: str = "sqlite:///./unilab_access.db"
    secret_key: str = "change-this-in-production-use-a-long-random-secret"
    access_token_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173"
    backup_dir: str = "./backups"
    heartbeat_timeout_seconds: int = 45

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def backup_path(self) -> Path:
        p = Path(self.backup_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()
