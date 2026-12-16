import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.common import CreatedMixin, JSONType, TimestampMixin, dt
from app.models.enums import PAYMENT_STATUSES, check


class Payment(TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        sa.UniqueConstraint("provider", "provider_order_id"),
        sa.CheckConstraint(check("status", PAYMENT_STATUSES), name="status_valid"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("cases.id", ondelete="RESTRICT"), index=True)
    provider: Mapped[str] = mapped_column(sa.String(32))
    provider_order_id: Mapped[str | None] = mapped_column(sa.String(100))
    idempotency_key: Mapped[str] = mapped_column(sa.String(64), unique=True)
    amount_minor: Mapped[int]  # smallest currency unit (paise); taken from system configuration, never hard-coded
    currency: Mapped[str] = mapped_column(sa.String(3), default="INR")
    status: Mapped[str] = mapped_column(sa.String(16), default="created")
    paid_at: Mapped[datetime | None] = dt()


class PaymentEvent(CreatedMixin, Base):
    __tablename__ = "payment_events"
    __table_args__ = (sa.UniqueConstraint("provider", "provider_event_id"),)  # webhook idempotency
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    payment_id: Mapped[uuid.UUID | None] = mapped_column(sa.ForeignKey("payments.id", ondelete="SET NULL"), index=True)
    provider: Mapped[str] = mapped_column(sa.String(32))
    provider_event_id: Mapped[str] = mapped_column(sa.String(100))
    event_type: Mapped[str] = mapped_column(sa.String(60))
    signature_valid: Mapped[bool]
    payload: Mapped[dict | None] = mapped_column(JSONType)  # must be redacted before storing
    processed_at: Mapped[datetime | None] = dt()
