"""Import every model so Base.metadata (used by Alembic) is complete."""
from app.models.ai import AiFinalResult, AiProcessingRun, AiProviderResponse
from app.models.audit import AuditEvent
from app.models.base import Base
from app.models.case import Case, CaseImage, ImageMetadata
from app.models.consent import ConsentRecord
from app.models.notification import Notification
from app.models.payment import Payment, PaymentEvent
from app.models.report import GeneratedReport
from app.models.specialist import SpecialistAssignment, SpecialistOpinion
from app.models.sysconfig import SystemConfiguration
from app.models.user import AuthSession, PasswordResetToken, SpecialistProfile, User, UserRole

__all__ = [n for n in dir() if n[0].isupper()]
