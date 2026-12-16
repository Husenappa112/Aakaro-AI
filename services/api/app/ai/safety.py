"""Safety layer applied to every result before a user sees it.

All user-facing wording below is DRAFT and must be approved by the clinical lead before launch."""
from dataclasses import dataclass

from app.ai.reconcile import Reconciled

REASSURANCE = ("harmless", "benign", "nothing to worry", "no cause for concern", "not serious", "nothing serious", "no need to see")
DEFINITIVE = ("definitely", "confirmed diagnosis", "diagnosis is", "you have ", "this is cancer", "certainly")

STANDARD_LIMITATIONS = [
    "This is AI-generated preliminary information, not a diagnosis.",
    "It cannot replace an in-person examination, histopathology, a biopsy or a specialist's judgment.",
    "Only the submitted image was considered, not your history or symptoms.",
]
ESCALATION_MESSAGE = (
    "Some aspects could not be cleared by this tool. Please arrange an examination with a dentist or doctor soon, "
    "and sooner still if you have pain, bleeding, swelling, a sore that is not healing, or a lump or patch."
)
BASE_NEXT_STEP = "Discuss these images with a dentist or doctor, who can examine you in person."
RETAKE_STEP = "Retake the photo or X-ray in good light, in focus and at higher resolution, then try again."


@dataclass
class FinalContent:
    outcome: str
    observations: list[dict]
    considerations: list[dict]
    limitations: list[str]
    next_steps: list[str]
    urgency_flag: str
    safety_checks: dict


def _filter(items: list[dict]) -> tuple[list[dict], int]:
    kept, removed = [], 0
    for it in items:
        low = it["text"].lower()
        if any(p in low for p in REASSURANCE + DEFINITIVE):
            removed += 1
        else:
            kept.append(it)
    return kept, removed


def apply_safety(rec: Reconciled) -> FinalContent:
    if rec.outcome == "insufficient_quality":
        return FinalContent(
            outcome="insufficient_quality", observations=[], considerations=[],
            limitations=STANDARD_LIMITATIONS + ["The image was not clear enough, so no result is given."],
            next_steps=[RETAKE_STEP, BASE_NEXT_STEP], urgency_flag="none",
            safety_checks={"outcome": "insufficient_quality", "removed_statements": 0, "escalated": False,
                           "disagreement": False, "escalation_message": None},
        )
    obs, r1 = _filter(rec.observations)
    cons, r2 = _filter(rec.considerations)
    escalate = rec.suspicious or rec.urgency == "urgent" or rec.disagreement or rec.confidence == "low"
    urgency = "urgent" if (rec.suspicious or rec.urgency == "urgent") else ("routine" if escalate else rec.urgency)
    steps = [BASE_NEXT_STEP] + ([ESCALATION_MESSAGE] if escalate else [])
    return FinalContent(
        outcome="ok", observations=obs, considerations=cons,
        limitations=STANDARD_LIMITATIONS + rec.provider_limitations, next_steps=steps, urgency_flag=urgency,
        safety_checks={"outcome": "ok", "removed_statements": r1 + r2, "escalated": escalate,
                       "disagreement": rec.disagreement, "escalation_message": ESCALATION_MESSAGE if escalate else None},
    )
