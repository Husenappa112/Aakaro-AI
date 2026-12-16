import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class OpinionIn(BaseModel):
    provisional_opinion: str = Field(min_length=10, max_length=10000)
    limitations: str | None = Field(default=None, max_length=5000)
    further_examination_required: bool | None = None
    biopsy_consideration: str | None = Field(default=None, max_length=24)
    referral_recommendation: str | None = Field(default=None, max_length=5000)
    teleconsult_link: str | None = Field(default=None, max_length=500)


class OpinionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    case_id: uuid.UUID
    version: int
    status: str
    provisional_opinion: str | None
    limitations: str | None
    further_examination_required: bool | None
    biopsy_consideration: str | None
    referral_recommendation: str | None
    teleconsult_link: str | None
    submitted_at: datetime | None


class SpecialistImageOut(BaseModel):
    id: uuid.UUID
    modality: str
    original_filename: str | None = None
    content_type: str


class SpecialistCaseOut(BaseModel):
    id: uuid.UUID
    case_ref: str
    status: str
    clinical_question: str | None
    submitted_at: datetime | None
    image_count: int
    images: list[SpecialistImageOut] = []
    opinion: OpinionOut | None = None
