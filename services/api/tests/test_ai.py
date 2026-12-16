from app.ai.adapters.mock import MockAdapter
from app.ai.reconcile import reconcile
from app.ai.safety import apply_safety
from app.ai.schemas import ProviderFinding
from tests.helpers import jpeg, new_client, signup, upload


def finding(**kw):
    base = dict(image_quality_adequate=True, observations=["a"], considerations=[], suspicious_features=False,
                urgency="none", confidence="high", limitations=[])
    return ProviderFinding(**{**base, **kw})


def test_reconcile_takes_most_cautious_and_flags_disagreement():
    r = reconcile([finding(), finding(urgency="urgent", suspicious_features=True, observations=["a", "b"])])
    assert r.urgency == "urgent" and r.suspicious and r.disagreement
    assert {o["text"]: o["providers_agreeing"] for o in r.observations} == {"a": 2, "b": 1}


def test_reconcile_abstains_on_poor_quality():
    r = reconcile([finding(), finding(image_quality_adequate=False)])
    assert r.outcome == "insufficient_quality"
    out = apply_safety(r)
    assert out.observations == [] and "Retake" in out.next_steps[0]


def test_safety_removes_reassurance_and_escalates_low_confidence():
    r = reconcile([finding(observations=["This looks harmless", "A white area is visible"], confidence="low")])
    out = apply_safety(r)
    assert [o["text"] for o in out.observations] == ["A white area is visible"]
    assert out.safety_checks["removed_statements"] == 1
    assert out.safety_checks["escalated"] is True
    assert out.urgency_flag == "routine"


def test_suspicious_is_urgent():
    out = apply_safety(reconcile([finding(suspicious_features=True)]))
    assert out.urgency_flag == "urgent" and out.safety_checks["escalation_message"]


def test_provider_failure_marks_case_failed_then_retry_works(ctx, monkeypatch):
    client, _, _ = ctx
    signup(client)
    case = client.post("/cases/free", json={}).json()
    upload(client, case["id"], jpeg())

    class Broken:
        name, model_version, is_mock = "broken", "x", False

        def analyze(self, images, prompt):
            raise TimeoutError("provider timed out")

    class BadShape(Broken):
        name = "badshape"

        def analyze(self, images, prompt):
            return {"hello": "world"}

    monkeypatch.setattr("app.ai.orchestrator.get_adapters", lambda: [Broken(), BadShape()])
    assert client.post(f"/cases/{case['id']}/analyze").status_code == 202
    detail = client.get(f"/cases/{case['id']}").json()
    assert detail["status"] == "AI_FAILED" and detail["failure_code"] == "all_providers_failed"

    monkeypatch.setattr("app.ai.orchestrator.get_adapters", lambda: [Broken(), MockAdapter()])
    assert client.post(f"/cases/{case['id']}/analyze").status_code == 202  # one provider failing is tolerated
    assert client.get(f"/cases/{case['id']}").json()["status"] == "AI_COMPLETED"
