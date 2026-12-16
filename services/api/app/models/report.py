import uuid

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.common import CreatedMixin
from app.models.enums import REPORT_TYPES, check


class GeneratedReport(CreatedMixin, Base):
    __tablename__ = "generated_reports"
    __table_args__ = (
        sa.UniqueConstraint("case_id", "report_type", "version"),
        sa.CheckConstraint(check("report_type", REPORT_TYPES), name="type_valid"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("cases.id", ondelete="RESTRICT"), index=True)
    report_type: Mapped[str] = mapped_column(sa.String(16))
    version: Mapped[int] = mapped_column(default=1)
    ai_result_id: Mapped[uuid.UUID | None] = mapped_column(sa.ForeignKey("ai_final_results.id", ondelete="RESTRICT"))
    opinion_id: Mapped[uuid.UUID | None] = mapped_column(sa.ForeignKey("specialist_opinions.id", ondelete="RESTRICT"))
    storage_key: Mapped[str] = mapped_column(sa.String(500), unique=True)
    sha256: Mapped[str] = mapped_column(sa.String(64))
