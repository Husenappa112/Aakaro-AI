from fastapi.testclient import TestClient

from app.db import session
from app.main import app

client = TestClient(app)


def test_live():
    r = client.get("/health/live")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.headers["x-request-id"]


def test_ready_ok(monkeypatch):
    monkeypatch.setattr(session, "check_database", lambda: True)
    assert client.get("/health/ready").status_code == 200


def test_ready_degraded(monkeypatch):
    monkeypatch.setattr(session, "check_database", lambda: False)
    r = client.get("/health/ready")
    assert r.status_code == 503
    assert r.json()["checks"]["database"] == "unavailable"


def test_error_shape():
    r = client.get("/does-not-exist")
    assert r.status_code == 404
