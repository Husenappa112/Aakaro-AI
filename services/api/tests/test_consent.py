from tests.conftest import REG


def test_notices_are_public_and_versioned(ctx):
    client, _, _ = ctx
    r = client.get("/consent/notices")
    assert r.status_code == 200
    purposes = {n["purpose"]: n for n in r.json()}
    assert purposes["image_processing"]["required"] is True
    assert purposes["image_processing"]["version"]


def test_grant_and_withdraw(ctx):
    client, _, _ = ctx
    assert client.post("/consent", json={"purpose": "image_processing"}).status_code == 401
    client.post("/auth/register", json=REG)
    status = {c["purpose"]: c for c in client.get("/consent/me").json()}
    assert status["image_processing"]["granted"] is False
    assert client.post("/consent", json={"purpose": "image_processing"}).status_code == 201
    status = {c["purpose"]: c for c in client.get("/consent/me").json()}
    assert status["image_processing"]["granted"] is True
    assert status["research_use"]["granted"] is False  # optional consents are separate
    assert client.post("/consent/withdraw", json={"purpose": "image_processing"}).json()["withdrawn"] == 1
    status = {c["purpose"]: c for c in client.get("/consent/me").json()}
    assert status["image_processing"]["granted"] is False


def test_unknown_purpose_rejected(ctx):
    client, _, _ = ctx
    client.post("/auth/register", json=REG)
    assert client.post("/consent", json={"purpose": "marketing"}).status_code == 422
