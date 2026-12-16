from pydantic import BaseModel


class InstallationOut(BaseModel):
    installation_id: str
    lab_id: str
    product_version: str
    schema_version: str
    installed_at: str
    updated_at: str
    settings: dict[str, object]
