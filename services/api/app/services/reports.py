import hashlib
from sqlalchemy.orm import Session

from app.integrations.storage import ObjectStorage
from app.models.report import GeneratedReport
from app.models.specialist import SpecialistOpinion


def simple_pdf(title: str, lines: list[str]) -> bytes:
    ops = ["BT /F1 10 Tf 50 780 Td 14 TL"]
    for raw in lines[:48]:
        text = raw.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        ops.append(f"({text[:100]}) Tj T*")
    ops.append("ET")
    stream = "\n".join(ops)
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
        f"<< /Length {len(stream.encode('latin-1', 'replace'))} >>\nstream\n{stream}\nendstream",
    ]
    pdf = "%PDF-1.4\n"
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(pdf.encode("latin-1", "replace")))
        pdf += f"{number} 0 obj\n{obj}\nendobj\n"
    xref = len(pdf.encode("latin-1", "replace"))
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for offset in offsets[1:]:
        pdf += f"{offset:010d} 00000 n \n"
    pdf += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF"
    return pdf.encode("latin-1", "replace")


def create_specialist_report(db: Session, storage: ObjectStorage, case_id, opinion: SpecialistOpinion) -> GeneratedReport:
    text = [
        "AaKaro AI - Specialist Opinion",
        f"Opinion version: {opinion.version}",
        "",
        "Provisional opinion:",
        opinion.provisional_opinion or "",
        "Limitations:",
        opinion.limitations or "Not provided",
        "Further examination required:",
        "Yes" if opinion.further_examination_required else "No" if opinion.further_examination_required is False else "Not specified",
        "Biopsy consideration:",
        opinion.biopsy_consideration or "Not specified",
        "Referral recommendation:",
        opinion.referral_recommendation or "Not provided",
        "",
        "This report is a specialist opinion and does not replace emergency medical assessment.",
    ]
    data = simple_pdf("Specialist Opinion", text)
    digest = hashlib.sha256(data).hexdigest()
    version = opinion.version
    key = f"reports/{case_id}/{version}/specialist.pdf"
    storage.put(key, data, "application/pdf")
    report = GeneratedReport(
        case_id=case_id,
        report_type="specialist",
        version=version,
        opinion_id=opinion.id,
        storage_key=key,
        sha256=digest,
    )
    db.add(report)
    return report
