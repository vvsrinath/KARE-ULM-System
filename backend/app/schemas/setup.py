from pydantic import BaseModel, Field


class FirstAdminSetupRequest(BaseModel):
    username: str = Field(default="admin", min_length=3, max_length=100)
    full_name: str = Field(default="Srinath V V", min_length=1, max_length=200)
    password: str = Field(min_length=8, max_length=200)
    licence_public_key: str | None = Field(default=None, max_length=500)
