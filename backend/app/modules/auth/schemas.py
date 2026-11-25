from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.validation import validate_vn_birth_date, validate_vn_citizen_id


class LoginInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if " " in value:
            raise ValueError("Invalid account identifier")
        return value


class UserOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: str
    display_name: str
    is_active: bool
    must_change_password: bool
    roles: list[str]
    permissions: list[str]


class TokenOutput(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOutput


class ChangePasswordInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class PasswordRecoveryRequestInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    identity: str = Field(min_length=3, max_length=254)
    citizen_id: str = Field(min_length=6, max_length=30)
    date_of_birth: date

    @field_validator("identity")
    @classmethod
    def normalize_identity(cls, value: str) -> str:
        return LoginInput.normalize_email(value)

    @field_validator("citizen_id")
    @classmethod
    def normalize_citizen_id(cls, value: str) -> str:
        return validate_vn_citizen_id(value, allow_empty=False)

    @field_validator("date_of_birth")
    @classmethod
    def valid_birth_date(cls, value: date) -> date:
        return validate_vn_birth_date(value)
