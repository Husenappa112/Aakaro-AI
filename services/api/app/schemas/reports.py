import uuid
from datetime import datetime
from pydantic import BaseModel


class ReportOut(BaseModel):
    id: uuid.UUID
    report_type: str
    version: int
    created_at: datetime
