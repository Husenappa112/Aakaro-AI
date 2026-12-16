from app.core.security import hash_password
from app.integrations.storage import get_storage
from app.main import app
from app.models.case import Case, CaseImage
from app.models.enums import CaseStatus, ServiceType
from app.models.user import SpecialistProfile, User, UserRole
from app.services.reports import simple_pdf
from app.services.specialist import assign_case
from tests.helpers import jpeg, new_client


def register_user(db, email, role, specialist_status=None):
    user = User(email=email, password_hash=hash_password("correct-horse-1"), full_name=email)
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role=role))
    if specialist_status is not None:
        db.add(SpecialistProfile(user_id=user.id, verification_status=specialist_status))
    db.commit()
    return user


def login_as(email: str):
    c = new_client()
    r = c.post("/auth/login", json={"email": email, "password": "correct-horse-1"})
    assert r.status_code == 200, r.text
    return c


def test_specialist_models_and_reports(ctx):
    _client, _sender, Session = ctx
    db = Session()
    patient = register_user(db, "patient@example.com", "patient")
    specialist = register_user(db, "specialist@example.com", "specialist", "verified")
    admin = register_user(db, "admin@example.com", "admin")
    case = Case(
        case_ref="AK-TEST-1",
        user_id=patient.id,
        service_type=ServiceType.PAID,
        status=CaseStatus.SPECIALIST_QUEUE,
    )
    db.add(case)
    db.commit()

    assignment = assign_case(db, admin, case, specialist.id)
    db.commit()
    assert assignment.status == "active"
    assert case.status == CaseStatus.ASSIGNED

    pdf = simple_pdf("Test", ["AaKaro AI", "Synthetic report"])
    assert pdf.startswith(b"%PDF")
    assert b"Tj T*" in pdf
    db.close()


def test_phases_6_to_9_end_to_end(ctx):
    _client, _sender, Session = ctx
    db = Session()
    patient = register_user(db, "pat2@example.com", "patient")
    outsider = register_user(db, "outsider@example.com", "patient")
    specialist = register_user(db, "spec2@example.com", "specialist", "pending")
    admin = register_user(db, "adm2@example.com", "admin")

    storage = app.dependency_overrides[get_storage]()
    img_bytes = jpeg()
    key = "cases/test/img1.jpg"
    storage.put(key, img_bytes, "image/jpeg")

    case = Case(
        case_ref="AK-PAID-100",
        user_id=patient.id,
        service_type=ServiceType.PAID,
        status=CaseStatus.SPECIALIST_QUEUE,
        clinical_question="White patch on buccal mucosa for 3 weeks",
    )
    db.add(case)
    db.flush()
    img = CaseImage(
        case_id=case.id,
        modality="oral_photo",
        storage_key=key,
        content_type="image/jpeg",
        size_bytes=len(img_bytes),
        sha256="0" * 64,
        original_filename="lesion.jpg",
    )
    db.add(img)
    db.commit()
    case_id = str(case.id)
    img_id = str(img.id)
    spec_id = str(specialist.id)
    db.close()

    pat_c = login_as("pat2@example.com")
    out_c = login_as("outsider@example.com")
    spec_c = login_as("spec2@example.com")
    adm_c = login_as("adm2@example.com")

    # Role gates & unverified specialist gate
    assert pat_c.get("/admin/users").status_code == 403
    assert spec_c.get("/specialist/cases").status_code == 403

    # Phase 7: Admin verifies specialist, sets price, lists cases, assigns case, checks stats
    assert adm_c.post("/admin/config/paid-opinion-price", json={"amount_minor": 49900, "currency": "INR", "unit": "case"}).status_code == 200
    assert adm_c.post(f"/admin/specialists/{spec_id}/verification", json={"action": "verify"}).status_code == 200
    cases_res = adm_c.get("/admin/cases?status=SPECIALIST_QUEUE")
    assert cases_res.status_code == 200
    assert any(c["id"] == case_id for c in cases_res.json())

    assign_res = adm_c.post(f"/admin/cases/{case_id}/assign", json={"specialist_user_id": spec_id})
    assert assign_res.status_code == 200
    assert assign_res.json()["case_status"] == "ASSIGNED"

    stats_res = adm_c.get("/admin/stats")
    assert stats_res.status_code == 200
    assert stats_res.json()["active_assignments"] == 1

    # Phase 6: Specialist inbox, image access, start review, save draft, submit opinion
    inbox = spec_c.get("/specialist/cases")
    assert inbox.status_code == 200
    assert len(inbox.json()) == 1
    assert inbox.json()[0]["image_count"] == 1

    img_res = spec_c.get(f"/specialist/cases/{case_id}/images/{img_id}/file")
    assert img_res.status_code == 200
    assert img_res.headers["content-type"] == "image/jpeg"

    assert spec_c.post(f"/specialist/cases/{case_id}/start").json()["case_status"] == "IN_REVIEW"

    draft = spec_c.put(
        f"/specialist/cases/{case_id}/opinion",
        json={
            "provisional_opinion": "Keratotic lesion likely frictional; clinical correlation advised.",
            "limitations": "2D photograph only",
            "further_examination_required": True,
            "biopsy_consideration": "consider",
            "referral_recommendation": "Oral medicine evaluation",
        },
    )
    assert draft.status_code == 200
    assert draft.json()["status"] == "draft"

    submitted = spec_c.post(f"/specialist/cases/{case_id}/submit")
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "submitted"

    # Phase 8: Specialist report generation & patient download
    rep_res = spec_c.post(f"/reports/cases/{case_id}/specialist")
    assert rep_res.status_code == 200
    report_id = rep_res.json()["id"]

    assert pat_c.get(f"/reports/cases/{case_id}").status_code == 200
    assert out_c.get(f"/reports/cases/{case_id}").status_code == 403

    pdf_res = pat_c.get(f"/reports/{report_id}/file")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")

    # Phase 9: Patient notifications & delivery acknowledgment
    notifs = pat_c.get("/notifications")
    assert notifs.status_code == 200
    events = {n["event_type"]: n for n in notifs.json()}
    assert "case.assigned" in events
    assert "report.completed" in events
    assert events["report.completed"]["status"] == "sent"

    ack = pat_c.post(f"/notifications/{events['report.completed']['id']}/delivered")
    assert ack.status_code == 200
    assert ack.json()["status"] == "delivered"
