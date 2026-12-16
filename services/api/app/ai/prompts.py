"""Versioned provider prompt. Change PROMPT_VERSION whenever the text changes. DRAFT: needs clinical review."""
import hashlib

PROMPT_VERSION = "draft-1"
PIPELINE_VERSION = "pipeline-draft-1"

PROMPT_TEXT = """You are assisting with PRELIMINARY screening information about oral images \
(mouth photographs, intraoral dental X-rays, OPG). You are NOT diagnosing.
Return ONLY JSON with exactly these keys:
image_quality_adequate (bool), observations (list of short factual strings describing what is visible),
considerations (list of short non-diagnostic things a clinician may want to check), suspicious_features (bool),
urgency ("none" | "routine" | "urgent"), confidence ("low" | "medium" | "high"), limitations (list of strings).
Rules: never state a definitive diagnosis; never say a finding is harmless or benign; if the image is unclear
set image_quality_adequate to false; if anything looks suspicious or you are unsure, set suspicious_features
to true and urgency to at least "routine"."""

PROMPT_HASH = hashlib.sha256(PROMPT_TEXT.encode()).hexdigest()
