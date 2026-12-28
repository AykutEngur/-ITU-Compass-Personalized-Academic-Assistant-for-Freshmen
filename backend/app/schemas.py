import re
from datetime import date
from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    display_name: str = Field(max_length=100)
    email: EmailStr
    password: str

    @field_validator("display_name")
    @classmethod
    def strip_name(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Display name must have at least 2 characters")
        return value

    @field_validator("password")
    @classmethod
    def check_password(cls, value):
        if len(value) < 8 or len(value) > 72:
            raise ValueError("Password must be 8 to 72 characters long")
        if not re.search(r"[A-Za-z]", value) or not re.search(r"[0-9]", value):
            raise ValueError("Password must contain at least one letter and one number")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    user_id: int
    email: str
    display_name: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class DepartmentOut(BaseModel):
    department_id: int
    code: str
    name: str


class CurriculumOut(BaseModel):
    curriculum_version_id: int
    department_code: str
    entry_year_from: int
    entry_year_to: int | None


class ProfileUpdate(BaseModel):
    department_id: int
    entry_year: int
    class_level: int = Field(ge=1, le=4)
    research_interests: str | None = Field(default=None, max_length=1000)

    @field_validator("entry_year")
    @classmethod
    def check_year(cls, value):
        if value < 2000 or value > date.today().year:
            raise ValueError("Entry year is not valid")
        return value


class ProfileOut(BaseModel):
    display_name: str
    email: str
    department: DepartmentOut | None
    entry_year: int | None
    class_level: int | None
    research_interests: str | None
    curriculum: CurriculumOut | None
    is_complete: bool
    notice: str | None = None
