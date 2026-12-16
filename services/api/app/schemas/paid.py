import re
import uuid

from pydantic import BaseModel, EmailStr, Field, field_validator

_PHONE = re.compile(r"^\+[1-9]\d{7,14}$")


class PaidCaseIn(BaseModel):
    whatsapp_number: str
    email: EmailStr
    clinical_question: str = Field(min_length=10, max_length=2000)
    client_request_id: str | None = Field(default=None, max_length=64)

    @field_validator("whatsapp_number")
    @classmethod
    def _phone(cls, v: str) -> str:
        if not _PHONE.match(v):
            raise ValueError("Use international format, e.g. +919876543210.")
        return v


class OfferOut(BaseModel):
    available: bool
    amount_minor: int | None = None
    currency: str | None = None
    unit: str | None = None
    response_time_text: str | None = None


class CheckoutOut(BaseModel):
    payment_id: uuid.UUID
    provider: str
    order_id: str | None
    amount_minor: int
    currency: str
    status: str
    client_payload: dict


class SimulateIn(BaseModel):
    order_id: str
    outcome: str = Field(pattern="^(paid|failed)$")
