from pydantic import BaseModel


class InstallationOut(BaseModel):
    installation_id: str
    lab_id: str
    product_version: str
    schema_version: str
    installed_at: str
    updated_at: str
    settings: dict[str, object]


class SemesterStatusOut(BaseModel):
    cycle_id: str
    build_id: str
    product_version: str
    status: str
    locked: bool
    started_at: str
    expires_at: str
    seconds_remaining: int
    days_remaining: int
    progress_percent: float
    archive_path: str | None = None
    archived_at: str | None = None


class SemesterResetRequest(BaseModel):
    new_build_id: str | None = None
    start_at: str | None = None


class SemesterArchiveOut(BaseModel):
    cycle_id: str
    archive_path: str
    files: list[str]
    counts: dict[str, int]


class SemesterResetOut(BaseModel):
    previous_cycle_id: str
    new_cycle_id: str
    archive_path: str
    files: list[str]
    counts: dict[str, int]
    status: SemesterStatusOut
