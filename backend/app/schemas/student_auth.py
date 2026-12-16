from pydantic import BaseModel, Field


class StudentLoginRequest(BaseModel):
    register_no: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=200)
    device_id: str = Field(min_length=8, max_length=128)


class StudentLoginResponse(BaseModel):
    access_token: str
    token_type: str
    role: str
    register_no: str
    full_name: str
    must_change_password: bool
    previous_session_revoked: bool


class StudentChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=200)


class StudentMeOut(BaseModel):
    register_no: str
    full_name: str
    must_change_password: bool
    is_active: bool
