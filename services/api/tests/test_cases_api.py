from sqlalchemy import func, select

from app.models.ai import AiProcessingRun
from tests.helpers import jpeg, new_client, png, poor_jpeg, signup, upload


def test_consent_required_before_case(ctx):
    client, _, _ = ctx
    signup(client, consent=False)
    r = client.post("/cases/free", json={})
    assert r.status_code == 403 and r.json()["error"]["code"] == "consent_required"


def test_free_flow_end_to_end_in_mock_mode(ctx):
    client, _, Session = ctx
    signup(client)
    case = client.post("/cases/free", json={"client_request_id": "req-1"}).json()
    assert case["case_ref"].startswith("AK-") and case["status"] == "DRAFT"
    assert client.post("/cases/free", json={"client_request_id": "req-1"}).json()["id"] == case["id"]  # no duplicate case

    data = jpeg()
    r1 = upload(client, case["id"], data)
    assert r1.status_code == 201 and r1.json()["quality_status"] == "ok"
    assert upload(client, case["id"], data).json()["id"] == r1.json()["id"]  # same file twice -> same image
    assert upload(client, case["id"], png(), "b.png", "opg", "image/png").status_code == 201

    assert client.post(f"/cases/{case['id']}/analyze").status_code == 202
    assert client.post(f"/cases/{case['id']}/analyze").status_code == 202  # repeat: no second job
    with Session() as db:
        assert db.scalar(select(func.count()).select_from(AiProcessingRun)) == 1

    detail = client.get(f"/cases/{case['id']}").json()
    assert detail["status"] == "AI_COMPLETED" and detail["result_available"] and len(detail["images"]) == 2

    res = client.get(f"/cases/{case['id']}/result").json()
    assert res["is_mock"] is True and res["mock_notice"]
    assert res["providers"] == [{"provider": "mock", "model_version": "mock-synthetic-1"}]
    assert res["observations"][0]["text"].startswith("SYNTHETIC EXAMPLE")
    assert any("not a diagnosis" in x for x in res["limitations"])
    assert res["escalation_message"]  # mock output is low confidence, so it escalates
    assert "preliminary" in res["disclaimer"]

    assert upload(client, case["id"], jpeg()).status_code == 409  # locked after analysis


def test_upload_rejections(ctx):
    client, _, _ = ctx
    signup(client)
    cid = client.post("/cases/free", json={}).json()["id"]
    assert upload(client, cid, b"hello world", "x.jpg").status_code == 415
    assert upload(client, cid, jpeg()[:200]).status_code == 422
    assert upload(client, cid, jpeg(), modality="selfie").status_code == 422


def test_poor_image_is_not_analysed(ctx):
    client, _, _ = ctx
    signup(client)
    cid = client.post("/cases/free", json={}).json()["id"]
    r = upload(client, cid, poor_jpeg())
    assert r.status_code == 201 and r.json()["quality_status"] == "poor"
    a = client.post(f"/cases/{cid}/analyze")
    assert a.status_code == 422 and a.json()["error"]["code"] == "no_usable_images"
    assert client.get(f"/cases/{cid}/result").status_code == 404


def test_other_users_cannot_see_case_or_images(ctx):
    client, _, _ = ctx
    signup(client)
    cid = client.post("/cases/free", json={}).json()["id"]
    img = upload(client, cid, jpeg()).json()
    own = client.get(f"/cases/{cid}/images/{img['id']}/file")
    assert own.status_code == 200 and own.content[:3] == b"\xff\xd8\xff"
    assert own.headers["cache-control"] == "private, no-store"

    other = new_client()
    signup(other, "bob@example.com")
    assert other.get(f"/cases/{cid}").status_code == 404
    assert other.get(f"/cases/{cid}/images/{img['id']}/file").status_code == 404
    assert other.post(f"/cases/{cid}/analyze").status_code == 404
    assert new_client().get(f"/cases/{cid}").status_code == 401
