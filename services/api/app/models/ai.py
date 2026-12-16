import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.common import CreatedMixin, JSONType, dt
from app.models.enums import RUN_STATUSES, check


class AiProcessingRun(CreatedMixin, Base):
    __tablename__ = "ai_processing_runs"
    __table_args__ = (
        sa.UniqueConstraint("case_id", "idempotency_key"),  # avoid duplicate AI jobs
        sa.CheckConstraint(check("status", RUN_STATUSES), name="status_valid"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    idempotency_key: Mapped[str] = mapped_column(sa.String(64))
    status: Mapped[str] = mapped_column(sa.String(16), default="queued")
    is_mock: Mapped[bool] = mapped_column(default=False)
    pipeline_version: Mapped[str] = mapped_column(sa.String(40))
    prompt_version: Mapped[str] = mapped_column(sa.String(40))
    started_at: Mapped[datetime | None] = dt()
    finished_at: Mapped[datetime | None] = dt()
    error_code: Mapped[str | None] = mapped_column(sa.String(64))


class AiProviderResponse(CreatedMixin, Base):
    __tablename__ = "ai_provider_responses"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("ai_processing_runs.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(sa.String(32))
    model_version: Mapped[str] = mapped_column(sa.String(80))
    prompt_hash: Mapped[str | None] = mapped_column(sa.String(64))
    status: Mapped[str] = mapped_column(sa.String(16))
    latency_ms: Mapped[int | None]
    parsed_ok: Mapped[bool] = mapped_column(default=False)
    structured_response: Mapped[dict | None] = mapped_column(JSONType)
    error_code: Mapped[str | None] = mapped_column(sa.String(64))


class AiFinalResult(CreatedMixin, Base):
    __tablename__ = "ai_final_results"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    run_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("ai_processing_runs.id", ondelete="RESTRICT"), unique=True)
    is_mock: Mapped[bool] = mapped_column(default=False)
    observations: Mapped[dict | None] = mapped_column(JSONType)
    considerations: Mapped[dict | None] = mapped_column(JSONType)
    limitations: Mapped[dict | None] = mapped_column(JSONType)
    next_steps: Mapped[dict | None] = mapped_column(JSONType)
    urgency_flag: Mapped[str] = mapped_column(sa.String(16), default="none")
    safety_checks: Mapped[dict | None] = mapped_column(JSONType)
