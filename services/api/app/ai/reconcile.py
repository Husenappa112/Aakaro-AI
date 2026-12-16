"""Combine validated provider findings conservatively. Never concatenates raw answers."""
from dataclasses import dataclass, field

from app.ai.schemas import CONFIDENCE_ORDER, URGENCY_ORDER, ProviderFinding


@dataclass
class Reconciled:
    outcome: str  # 'ok' | 'insufficient_quality'
    observations: list[dict] = field(default_factory=list)  # {"text", "providers_agreeing"}
    considerations: list[dict] = field(default_factory=list)
    urgency: str = "none"
    suspicious: bool = False
    confidence: str = "high"
    provider_limitations: list[str] = field(default_factory=list)
    disagreement: bool = False


def _merge(lists: list[list[str]]) -> list[dict]:
    merged: dict[str, dict] = {}
    for items in lists:
        for text in {t.strip() for t in items if t.strip()}:
            entry = merged.setdefault(text.lower(), {"text": text, "providers_agreeing": 0})
            entry["providers_agreeing"] += 1
    return list(merged.values())


def reconcile(findings: list[ProviderFinding]) -> Reconciled:
    if any(not f.image_quality_adequate for f in findings):
        return Reconciled(outcome="insufficient_quality", urgency="none", confidence="low")
    urgencies = {f.urgency for f in findings}
    suspicious = {f.suspicious_features for f in findings}
    limits: list[str] = []
    for f in findings:
        for lim in f.limitations:
            if lim not in limits:
                limits.append(lim)
    return Reconciled(
        outcome="ok",
        observations=_merge([f.observations for f in findings]),
        considerations=_merge([f.considerations for f in findings]),
        urgency=max(urgencies, key=URGENCY_ORDER.__getitem__),  # most cautious wins
        suspicious=any(suspicious),
        confidence=min((f.confidence for f in findings), key=CONFIDENCE_ORDER.__getitem__),
        provider_limitations=limits,
        disagreement=len(urgencies) > 1 or len(suspicious) > 1,
    )
