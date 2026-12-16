"""Payment provider interface + a SANDBOX provider for development.

The sandbox simulates orders and signs webhooks with HMAC-SHA256. It moves no money. A real gateway
adapter (OPEN_DECISIONS 9) must implement PaymentProvider, be tested in the provider's sandbox, and be approved."""
import hashlib
import hmac
import json
import uuid
from dataclasses import dataclass
from typing import Mapping, Protocol

from app.core.config import get_settings
from app.core.errors import AppError


@dataclass
class ProviderOrder:
    order_id: str


@dataclass
class WebhookEvent:
    event_id: str
    event_type: str
    order_id: str
    status: str  # 'paid' | 'failed' | 'refunded'
    amount_minor: int
    currency: str


class PaymentProvider(Protocol):
    name: str

    def create_order(self, *, amount_minor: int, currency: str, receipt: str, idempotency_key: str) -> ProviderOrder: ...

    def checkout_payload(self, order_id: str) -> dict:
        """Data the browser needs to open the provider's checkout. Never contains secrets."""
        ...

    def parse_webhook(self, headers: Mapping[str, str], body: bytes) -> WebhookEvent | None:
        """Return the event ONLY if the signature is valid, else None."""
        ...

    def fetch_order_status(self, order_id: str) -> str | None:
        """'paid' | 'failed' | None (unknown). Used for reconciliation."""
        ...


class SandboxProvider:
    name = "sandbox"

    def __init__(self, secret: str):
        self.secret = secret

    def sign(self, body: bytes) -> str:
        return hmac.new(self.secret.encode(), body, hashlib.sha256).hexdigest()

    def create_order(self, *, amount_minor, currency, receipt, idempotency_key) -> ProviderOrder:
        return ProviderOrder(order_id="sbx_" + uuid.uuid4().hex)

    def checkout_payload(self, order_id: str) -> dict:
        return {"sandbox": True, "order_id": order_id}

    def parse_webhook(self, headers, body: bytes) -> WebhookEvent | None:
        sig = headers.get("x-sandbox-signature", "")
        if not self.secret or not hmac.compare_digest(sig, self.sign(body)):
            return None
        try:
            d = json.loads(body)
            return WebhookEvent(str(d["event_id"]), str(d["event_type"]), str(d["order_id"]), str(d["status"]),
                                int(d["amount_minor"]), str(d["currency"]))
        except (ValueError, KeyError, TypeError):
            return None

    def fetch_order_status(self, order_id: str) -> str | None:
        return None


def get_payment_provider() -> PaymentProvider:
    s = get_settings()
    if s.payment_provider == "sandbox" and s.app_env == "development":
        return SandboxProvider(s.payment_webhook_secret)
    raise AppError("payment_unavailable", "Payments are not available.", 503)
