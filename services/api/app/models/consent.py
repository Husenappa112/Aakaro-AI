import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.common import dt


class ConsentRecord(Base):
    """Append-only consent log. Withdrawal sets withdrawn_at; rows are never edited otherwise."""

    __tablename__ = "consent_records"
    __table_args__ = (sa.Index("ix_consent_user_purpose", "user_id", "purpose"),)
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("users.id", ondelete="CASCADE"))
    case_id: Mapped[uuid.UUID | None] = mapped_column(sa.ForeignKey("cases.id", ondelete="SET NULL"))
    purpose: Mapped[str] = mapped_column(sa.String(40))
    notice_version: Mapped[str] = mapped_column(sa.String(40))
    granted_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), server_default=sa.func.now())
    withdrawn_at: Mapped[datetime | None] = dt()
