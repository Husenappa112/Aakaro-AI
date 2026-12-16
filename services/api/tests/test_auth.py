from fastapi import Depends
from sqlalchemy import select

from app.api.deps import require_roles
from app.main import app
from app.models.audit import AuditEvent
from tests.conftest import REG


def test_register_login_me_logout(ctx):
    client, _, _ = ctx
    r = client.post("/auth/register", json=REG)
    assert r.status_code == 201
    assert r.json()["email"] == "ana@example.com"
    assert r.json()["roles"] == ["patient"]
    assert client.get("/auth/me").status_code == 200
    assert client.post("/auth/logout").status_code == 204
    assert client.get("/auth/me").status_code == 401


def test_duplicate_and_weak_password(ctx):
    client, _, _ = ctx
    assert client.post("/auth/register", json=REG).status_code == 201
    assert client.post("/auth/register", json=REG).status_code == 409
    assert client.post("/auth/register", json={**REG, "email": "b@example.com", "password": "short"}).status_code == 422


def test_login_failure_and_lockout(ctx):
    client, _, _ = ctx
    client.post("/auth/register", json=REG)
    client.post("/auth/logout")
    bad = {"email": REG["email"], "password": "wrong-password"}
    for _ in range(5):
        assert client.post("/auth/login", json=bad).status_code == 401
    good = {"email": REG["email"], "password": REG["password"]}
    assert client.post("/auth/login", json=good).status_code == 423


def test_csrf_header_required(ctx):
    client, _, _ = ctx
    r = client.post("/auth/register", json=REG, headers={"x-requested-with": "other"})
    assert r.status_code == 403


def test_password_reset_flow(ctx):
    client, sender, _ = ctx
    client.post("/auth/register", json=REG)
    assert client.post("/auth/password-reset/request", json={"email": "nobody@example.com"}).status_code == 202
    assert sender.sent == []  # unknown email: same response, nothing sent
    assert client.post("/auth/password-reset/request", json={"email": REG["email"]}).status_code == 202
    _, token = sender.sent[0]
    body = {"token": token, "new_password": "brand-new-pass-9"}
    assert client.post("/auth/password-reset/confirm", json=body).status_code == 200
    assert client.post("/auth/password-reset/confirm", json=body).status_code == 400  # single use
    assert client.get("/auth/me").status_code == 401  # old sessions revoked
    assert client.post("/auth/login", json={"email": REG["email"], "password": REG["password"]}).status_code == 401
    assert client.post("/auth/login", json={"email": REG["email"], "password": "brand-new-pass-9"}).status_code == 200


def test_rbac(ctx):
    client, _, _ = ctx

    @app.get("/_test/specialist-only")
    def _only(user=Depends(require_roles("specialist"))):
        return {"ok": True}

    assert client.get("/_test/specialist-only").status_code == 401
    client.post("/auth/register", json=REG)
    assert client.get("/_test/specialist-only").status_code == 403


def test_deletion_request_is_audited(ctx):
    client, _, Session = ctx
    client.post("/auth/register", json=REG)
    assert client.post("/me/deletion-request").status_code == 202
    with Session() as db:
        actions = [a for a in db.scalars(select(AuditEvent.action))]
    assert "account.deletion_requested" in actions
