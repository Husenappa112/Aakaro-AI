import json
from datetime import timedelta

from sqlalchemy import select

from app.core.time import utcnow
from app.integrations.payments import SandboxProvider, WebhookEvent
from app.models.audit import AuditEvent
from app.models.payment import Payment
from app.services import config as cfg
from app.services import payments as pay_svc
from tests.helpers import jpeg, new_client, signup, upload

PROVIDER = SandboxProvider("test-secret")
PRICE = 5000  # arbitrary test value, not the product price
CASE = {"whatsapp_number": "+919876543210", "email": "ana@example.com",
        "clinical_question": "There is a white patch on my cheek for three weeks."}


def set_price(Session, minor=PRICE, unit="image"):
    with Session() as db:
        cfg.set_value(db, cfg.PRICE_KEY, {"amount_minor": minor, "currency": "INR", "unit": unit})
        db.commit()


def webhook(client, order_id, status, amount, event_id="evt-1", sign=True, currency="INR"):
    body = json.dumps({"event_id": event_id, "event_type": f"sandbox.{status}", "order_id": order_id, "status": status,
                       "amount_minor": amount, "currency": currency}).encode()
    sig = PROVIDER.sign(body) if sign else "bad"
    return client.post("/payments/webhook/sandbox", content=body, headers={"x-sandbox-signature": sig})


def ready_case(client, Session, n_images=2):
    set_price(Session)
    signup(client)
    case = client.post("/paid/cases", json=CASE).json()
    for _ in range(n_images):
        assert upload(client, case["id"], jpeg()).status_code == 201
    return case


def status(client, cid):
    return client.get(f"/cases/{cid}").json()


def test_offer_unavailable_until_price_configured(ctx):
    client, _, Session = ctx
    assert client.get("/paid/offer").json() == {"available": False, "amount_minor": None, "currency": None,
                                                "unit": None, "response_time_text": None}
    signup(client)
    assert client.post("/paid/cases", json=CASE).status_code == 503  # cannot sell what has no approved price
    set_price(Session)
    assert client.get("/paid/offer").json()["amount_minor"] == PRICE


def test_paid_case_needs_consent_and_valid_contact(ctx):
    client, _, Session = ctx
    set_price(Session)
    signup(client, consent=False)
    assert client.post("/paid/cases", json=CASE).status_code == 403
    client.post("/consent", json={"purpose": "specialist_review"})
    assert client.post("/paid/cases", json={**CASE, "whatsapp_number": "12345"}).status_code == 422
    assert client.post("/paid/cases", json={**CASE, "clinical_question": "short"}).status_code == 422
    assert client.post("/paid/cases", json=CASE).status_code == 201


def test_checkout_needs_images_and_free_cases_cannot_pay(ctx):
    client, _, Session = ctx
    set_price(Session)
    signup(client)
    case = client.post("/paid/cases", json=CASE).json()
    assert client.post(f"/paid/cases/{case['id']}/checkout").status_code == 409
    free = client.post("/cases/free", json={}).json()
    assert client.post(f"/paid/cases/{free['id']}/checkout").json()["error"]["code"] == "wrong_service"


def test_full_paid_flow_only_verified_event_confirms(ctx):
    client, _, Session = ctx
    case = ready_case(client, Session, n_images=2)
    co = client.post(f"/paid/cases/{case['id']}/checkout")
    assert co.status_code == 200
    order = co.json()
    assert order["amount_minor"] == PRICE * 2 and order["client_payload"]["sandbox"] is True
    assert client.post(f"/paid/cases/{case['id']}/checkout").json()["payment_id"] == order["payment_id"]  # one live order
    assert status(client, case["id"])["status"] == "PAYMENT_PENDING"
    assert upload(client, case["id"], jpeg()).status_code == 409  # locked once payment started

    bad = webhook(client, order["order_id"], "paid", order["amount_minor"], sign=False)
    assert bad.status_code == 400
    assert status(client, case["id"])["status"] == "PAYMENT_PENDING"  # forged event changes nothing

    ok = webhook(client, order["order_id"], "paid", order["amount_minor"])
    assert ok.json() == {"result": "processed"}
    s = status(client, case["id"])
    assert s["status"] == "SPECIALIST_QUEUE" and s["payment_status"] == "paid"
    assert webhook(client, order["order_id"], "paid", order["amount_minor"]).json() == {"result": "duplicate"}


def test_wrong_amount_is_rejected(ctx):
    client, _, Session = ctx
    case = ready_case(client, Session)
    order = client.post(f"/paid/cases/{case['id']}/checkout").json()
    assert webhook(client, order["order_id"], "paid", 1).json() == {"result": "rejected"}
    assert status(client, case["id"])["status"] == "PAYMENT_PENDING"
    with Session() as db:
        assert "payment.amount_mismatch" in list(db.scalars(select(AuditEvent.action)))


def test_failed_payment_then_retry_succeeds_and_late_first_payment_is_flagged(ctx):
    client, _, Session = ctx
    case = ready_case(client, Session, n_images=1)
    first = client.post(f"/paid/cases/{case['id']}/checkout").json()
    webhook(client, first["order_id"], "failed", first["amount_minor"], "evt-f")
    assert status(client, case["id"])["status"] == "PAYMENT_FAILED"
    second = client.post(f"/paid/cases/{case['id']}/checkout").json()
    assert second["payment_id"] != first["payment_id"]
    webhook(client, second["order_id"], "paid", second["amount_minor"], "evt-p2")
    assert status(client, case["id"])["status"] == "SPECIALIST_QUEUE"
    webhook(client, first["order_id"], "paid", first["amount_minor"], "evt-p1")  # duplicate/late payment
    with Session() as db:
        by_id = {str(p.id): p.status for p in db.scalars(select(Payment))}
    assert by_id[first["payment_id"]] == "refund_pending" and by_id[second["payment_id"]] == "paid"
    assert status(client, case["id"])["status"] == "SPECIALIST_QUEUE"


def test_refund_event_marks_case_refunded(ctx):
    client, _, Session = ctx
    case = ready_case(client, Session, n_images=1)
    o = client.post(f"/paid/cases/{case['id']}/checkout").json()
    webhook(client, o["order_id"], "paid", o["amount_minor"], "e1")
    webhook(client, o["order_id"], "refunded", o["amount_minor"], "e2")
    s = status(client, case["id"])
    assert s["status"] == "REFUNDED" and s["payment_status"] == "refunded"


def test_expiry_and_late_payment(ctx):
    client, _, Session = ctx
    case = ready_case(client, Session, n_images=1)
    o = client.post(f"/paid/cases/{case['id']}/checkout").json()
    with Session() as db:
        for p in db.scalars(select(Payment)):
            p.created_at = utcnow() - timedelta(hours=3)
        db.commit()
        assert pay_svc.expire_stale(db, 60) == 1
        db.commit()
    assert status(client, case["id"])["status"] == "EXPIRED"
    webhook(client, o["order_id"], "paid", o["amount_minor"])
    assert status(client, case["id"])["status"] == "EXPIRED"  # money taken but case dead
    assert status(client, case["id"])["payment_status"] == "refund_pending"


def test_reconciliation_uses_provider_status(ctx):
    client, _, Session = ctx
    case = ready_case(client, Session, n_images=1)
    client.post(f"/paid/cases/{case['id']}/checkout")

    class Fake(SandboxProvider):
        def fetch_order_status(self, order_id):
            return "paid"

    with Session() as db:
        for p in db.scalars(select(Payment)):
            p.created_at = utcnow() - timedelta(hours=3)
        db.commit()
        assert pay_svc.reconcile_pending(db, Fake("x"), 60) == 1
        db.commit()
    assert status(client, case["id"])["status"] == "SPECIALIST_QUEUE"


def test_dev_simulator_and_ownership(ctx):
    client, _, Session = ctx
    case = ready_case(client, Session, n_images=1)
    o = client.post(f"/paid/cases/{case['id']}/checkout").json()
    other = new_client()
    signup(other, "bob@example.com")
    assert other.post(f"/paid/cases/{case['id']}/checkout").status_code == 404
    assert other.post("/paid/dev/simulate-payment", json={"order_id": o["order_id"], "outcome": "paid"}).status_code == 404
    assert client.post("/paid/dev/simulate-payment", json={"order_id": o["order_id"], "outcome": "paid"}).json() == {"result": "processed"}
    assert status(client, case["id"])["status"] == "SPECIALIST_QUEUE"


def test_cancel_before_payment(ctx):
    client, _, Session = ctx
    case = ready_case(client, Session, n_images=1)
    client.post(f"/paid/cases/{case['id']}/checkout")
    assert client.post(f"/paid/cases/{case['id']}/cancel").json()["status"] == "CANCELLED"
    assert client.post(f"/paid/cases/{case['id']}/checkout").status_code == 409
