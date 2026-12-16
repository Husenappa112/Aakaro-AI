import re
import uuid

from pydantic import BaseModel, EmailStr, Field, field_validator

_PHONE = re.compile(r"^\+[1-9]\d{7,14}$")


def _strong(p: str) -> str:
    if len(p) < 10 or len(p) > 128:
        raise ValueError("Password must be 10 to 128 characters.")
    return p


class RegisterIn(BaseModel):
    email: EmailStr
    password: str
    full_name: str = Field(min_length=1, max_length=120)
    whatsapp_number: str | None = None

    @field_validator("password")
    @classmethod
    def _pw(cls, v: str) -> str:
        return _strong(v)

    @field_validator("whatsapp_number")
    @classmethod
    def _phone(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        if not _PHONE.match(v):
            raise ValueError("Use international format, e.g. +919876543210.")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class ResetRequestIn(BaseModel):
    email: EmailStr


class ResetConfirmIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _pw(cls, v: str) -> str:
        return _strong(v)


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    whatsapp_number: str | None
    roles: list[str]

    @classmethod
    def from_user(cls, u) -> "UserOut":
        return cls(id=u.id, email=u.email, full_name=u.full_name, whatsapp_number=u.whatsapp_number, roles=u.role_names)
