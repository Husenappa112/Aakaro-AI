import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class CreateCaseIn(BaseModel):
    client_request_id: str | None = Field(default=None, max_length=64)


class ImageOut(BaseModel):
    id: uuid.UUID
    modality: str
    original_filename: str
    quality_status: str
    quality_notes: str | None
    scan_status: str


class CaseOut(BaseModel):
    id: uuid.UUID
    case_ref: str
    service_type: str
    status: str
    created_at: datetime
    images: list[ImageOut] = []
    result_available: bool = False
    failure_code: str | None = None
    payment_status: str | None = None


class ObservationOut(BaseModel):
    text: str
    providers_agreeing: int


class ResultOut(BaseModel):
    case_ref: str
    outcome: str  # 'ok' | 'insufficient_quality'
    is_mock: bool
    mock_notice: str | None
    observations: list[ObservationOut]
    considerations: list[ObservationOut]
    limitations: list[str]
    next_steps: list[str]
    urgency: str
    escalation_message: str | None
    providers: list[dict]
    processed_at: datetime
    disclaimer: str
