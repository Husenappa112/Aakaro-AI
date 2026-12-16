import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.common import JSONType


class SystemConfiguration(Base):
    """Runtime configuration (e.g. specialist-opinion price, supported image formats). No secrets."""

    __tablename__ = "system_configuration"
    key: Mapped[str] = mapped_column(sa.String(100), primary_key=True)
    value: Mapped[dict | None] = mapped_column(JSONType)
    description: Mapped[str | None] = mapped_column(sa.String(255))
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(sa.ForeignKey("users.id", ondelete="SET NULL"))
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()
    )
