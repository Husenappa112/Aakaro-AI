import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.common import CreatedMixin, TimestampMixin, dt
from app.models.enums import ASSIGNMENT_STATUSES, OPINION_STATUSES, check

_ACTIVE = sa.text("status = 'active'")


class SpecialistAssignment(CreatedMixin, Base):
    __tablename__ = "specialist_assignments"
    __table_args__ = (
        sa.CheckConstraint(check("status", ASSIGNMENT_STATUSES), name="status_valid"),
        # at most one active assignment per case
        sa.Index("uq_assignment_one_active", "case_id", unique=True, postgresql_where=_ACTIVE, sqlite_where=_ACTIVE),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("cases.id", ondelete="CASCADE"), index=True)
    specialist_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("specialist_profiles.id", ondelete="RESTRICT"), index=True)
    assigned_by_id: Mapped[uuid.UUID | None] = mapped_column(sa.ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(sa.String(16), default="active")
    released_at: Mapped[datetime | None] = dt()


class SpecialistOpinion(TimestampMixin, Base):
    """Versioned. Submitted versions are immutable; amendments create a new version."""

    __tablename__ = "specialist_opinions"
    __table_args__ = (
        sa.UniqueConstraint("case_id", "version"),
        sa.CheckConstraint(check("status", OPINION_STATUSES), name="status_valid"),
    )
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("cases.id", ondelete="RESTRICT"), index=True)
    specialist_id: Mapped[uuid.UUID] = mapped_column(sa.ForeignKey("specialist_profiles.id", ondelete="RESTRICT"))
    version: Mapped[int] = mapped_column(default=1)
    status: Mapped[str] = mapped_column(sa.String(16), default="draft")
    provisional_opinion: Mapped[str | None] = mapped_column(sa.Text)
    limitations: Mapped[str | None] = mapped_column(sa.Text)
    further_examination_required: Mapped[bool | None]
    biopsy_consideration: Mapped[str | None] = mapped_column(sa.String(24))
    referral_recommendation: Mapped[str | None] = mapped_column(sa.Text)
    teleconsult_link: Mapped[str | None] = mapped_column(sa.String(500))
    submitted_at: Mapped[datetime | None] = dt()
