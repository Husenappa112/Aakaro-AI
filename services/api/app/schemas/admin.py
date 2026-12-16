import uuid
from datetime import datetime
from pydantic import BaseModel, Field


class SpecialistVerifyIn(BaseModel):
    action: str = Field(pattern="^(verify|reject|suspend)$")


class ConfigIn(BaseModel):
    amount_minor: int = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)
    unit: str = Field(pattern="^(case|image)$")


class AssignIn(BaseModel):
    specialist_user_id: uuid.UUID


class AdminUserOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    roles: list[str]
    is_active: bool
    deletion_requested_at: datetime | None
    specialist_verification_status: str | None = None


class AdminCaseOut(BaseModel):
    id: uuid.UUID
    case_ref: str
    service_type: str
    status: str
    clinical_question: str | None
    user_email: str
    created_at: datetime
    assigned_specialist_user_id: uuid.UUID | None = None
