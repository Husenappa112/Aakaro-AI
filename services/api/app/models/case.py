import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.common import JSONType, TimestampMixin, dt
from app.models.enums import (
    IMAGE_MODALITIES, QUALITY_STATUSES, SCAN_STATUSES, CaseStatus, ServiceType, check,
)


class Case(TimestampMixin, Base):
    __tablename__ = "cases"
    __table_args__ = (
        sa.CheckConstraint(check("status", CaseStatus.ALL), name="status_valid"),
        sa.CheckConstraint(check("service_type", ServiceType.ALL), name="service_type_valid"),
        sa.UniqueConstraint("user_id", "client_request_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_ref: Mapped[str] = mapped_column(sa.String(24), unique=True)
    user_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    service_type: Mapped[str] = mapped_column(sa.String(8))
    status: Mapped[str] = mapped_column(sa.String(32), default=CaseStatus.DRAFT, index=True)
    clinical_question: Mapped[str | None] = mapped_column(sa.Text)
    contact_whatsapp: Mapped[str | None] = mapped_column(sa.String(20))
    contact_email: Mapped[str | None] = mapped_column(sa.String(320))
    client_request_id: Mapped[str | None] = mapped_column(sa.String(64))  # duplicate-submission protection
    submitted_at: Mapped[datetime | None] = dt()


class CaseImage(TimestampMixin, Base):
    __tablename__ = "case_images"
    __table_args__ = (
        sa.UniqueConstraint("case_id", "sha256"),
        sa.CheckConstraint(check("modality", IMAGE_MODALITIES), name="modality_valid"),
        sa.CheckConstraint(check("quality_status", QUALITY_STATUSES), name="quality_valid"),
        sa.CheckConstraint(check("scan_status", SCAN_STATUSES), name="scan_valid"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    storage_key: Mapped[str] = mapped_column(sa.String(500), unique=True)  # object storage key; no binaries in DB
    original_filename: Mapped[str] = mapped_column(sa.String(255))
    content_type: Mapped[str] = mapped_column(sa.String(50))
    size_bytes: Mapped[int] = mapped_column(sa.BigInteger)
    sha256: Mapped[str] = mapped_column(sa.String(64), index=True)
    modality: Mapped[str] = mapped_column(sa.String(16))
    quality_status: Mapped[str] = mapped_column(sa.String(16), default="pending")
    scan_status: Mapped[str] = mapped_column(sa.String(16), default="pending")
    deleted_at: Mapped[datetime | None] = dt()


class ImageMetadata(TimestampMixin, Base):
    __tablename__ = "image_metadata"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    image_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("case_images.id", ondelete="CASCADE"), unique=True)
    width: Mapped[int | None]
    height: Mapped[int | None]
    image_format: Mapped[str | None] = mapped_column(sa.String(10))
    quality_score: Mapped[float | None]
    quality_notes: Mapped[str | None] = mapped_column(sa.Text)
    exif_stripped: Mapped[bool] = mapped_column(default=False, server_default=sa.false())
    extra: Mapped[dict | None] = mapped_column(JSONType)
