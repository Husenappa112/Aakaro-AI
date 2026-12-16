import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.common import TimestampMixin, dt
from app.models.enums import NOTIFICATION_CHANNELS, NOTIFICATION_STATUSES, check


class Notification(TimestampMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (
        sa.CheckConstraint(check("channel", NOTIFICATION_CHANNELS), name="channel_valid"),
        sa.CheckConstraint(check("status", NOTIFICATION_STATUSES), name="status_valid"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("users.id", ondelete="CASCADE"), index=True)
    case_id: Mapped[uuid.UUID | None] = mapped_column(sa.ForeignKey("cases.id", ondelete="SET NULL"), index=True)
    channel: Mapped[str] = mapped_column(sa.String(16))
    event_type: Mapped[str] = mapped_column(sa.String(60))
    status: Mapped[str] = mapped_column(sa.String(16), default="pending")
    provider_message_id: Mapped[str | None] = mapped_column(sa.String(120))
    attempts: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[str | None] = mapped_column(sa.String(255))
    sent_at: Mapped[datetime | None] = dt()
