"""String vocabularies stored in the database (validated by CHECK constraints)."""


def check(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Role:
    PATIENT, SPECIALIST, ADMIN = "patient", "specialist", "admin"
    ALL = (PATIENT, SPECIALIST, ADMIN)


class ServiceType:
    FREE, PAID = "free", "paid"
    ALL = (FREE, PAID)


class CaseStatus:
    DRAFT = "DRAFT"
    UPLOADED = "UPLOADED"
    AI_PROCESSING = "AI_PROCESSING"
    AI_COMPLETED = "AI_COMPLETED"
    AI_FAILED = "AI_FAILED"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAYMENT_CONFIRMED = "PAYMENT_CONFIRMED"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    SPECIALIST_QUEUE = "SPECIALIST_QUEUE"
    ASSIGNED = "ASSIGNED"
    IN_REVIEW = "IN_REVIEW"
    AWAITING_INFORMATION = "AWAITING_INFORMATION"
    COMPLETED = "COMPLETED"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    REFUNDED = "REFUNDED"
    ALL = (
        DRAFT, UPLOADED, AI_PROCESSING, AI_COMPLETED, AI_FAILED, PAYMENT_PENDING, PAYMENT_CONFIRMED,
        PAYMENT_FAILED, SPECIALIST_QUEUE, ASSIGNED, IN_REVIEW, AWAITING_INFORMATION, COMPLETED, CLOSED,
        CANCELLED, EXPIRED, REFUNDED,
    )


VERIFICATION_STATUSES = ("pending", "verified", "rejected", "suspended")
IMAGE_MODALITIES = ("oral_photo", "intraoral_xray", "opg")
QUALITY_STATUSES = ("pending", "ok", "poor", "rejected")
SCAN_STATUSES = ("pending", "clean", "infected", "error")
RUN_STATUSES = ("queued", "running", "completed", "failed")
PAYMENT_STATUSES = ("created", "pending", "paid", "failed", "cancelled", "refund_pending", "refunded")
ASSIGNMENT_STATUSES = ("active", "released", "completed")
OPINION_STATUSES = ("draft", "submitted", "amended")
REPORT_TYPES = ("ai_preliminary", "specialist")
NOTIFICATION_CHANNELS = ("whatsapp", "email", "in_app")
NOTIFICATION_STATUSES = ("pending", "sent", "delivered", "failed")
