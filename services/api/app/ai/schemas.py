from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, Field

URGENCY_ORDER = {"none": 0, "routine": 1, "urgent": 2}
CONFIDENCE_ORDER = {"low": 0, "medium": 1, "high": 2}


class ProviderFinding(BaseModel):
    """The ONLY shape accepted from a provider. Anything else is treated as a failed response."""

    image_quality_adequate: bool
    observations: list[str] = Field(default_factory=list, max_length=20)
    considerations: list[str] = Field(default_factory=list, max_length=10)
    suspicious_features: bool
    urgency: Literal["none", "routine", "urgent"]
    confidence: Literal["low", "medium", "high"]
    limitations: list[str] = Field(default_factory=list, max_length=10)


@dataclass
class ImageInput:
    modality: str
    content_type: str
    data: bytes
