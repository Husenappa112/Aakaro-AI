# AI Orchestration (Phase 4: built with a MOCK provider only)
Flow: upload -> validation (magic bytes, size, decode, pixel cap, quality heuristics, scan status) -> `request_analysis` (consent, ownership, idempotency key) -> background job `ai/orchestrator.run_analysis` -> adapters -> `ProviderFinding` schema validation -> `reconcile` -> `apply_safety` -> `ai_final_results`.

## Modes
`AI_MODE=mock` (default): `MockAdapter` returns fixed synthetic text. Every result is flagged `is_mock`, the API returns a `mock_notice`, and the UI shows it in red. It says nothing about the uploaded image.
`AI_MODE=live`: **no real adapter exists yet**, so runs fail with `no_provider_configured`. Gemini, OpenAI and (if approved) Claude adapters must be written against `ai/adapters/base.py`, tested with real credentials, and cleared by data governance first.

## Rules implemented
- Providers must return the `ProviderFinding` JSON shape; anything else is recorded as `invalid_response`.
- One provider failing is tolerated; all failing -> run `failed`, case `AI_FAILED`, user can retry (new idempotency key).
- Duplicate jobs are ignored (unique case + idempotency key; job only runs if status is `queued`).
- Reconciliation is conservative: any provider saying image quality is inadequate -> abstain; most cautious urgency wins; any suspicious flag wins; lowest confidence wins; items merged by text with an agreement count. Raw answers are never concatenated.
- Safety layer: drops reassurance wording ("harmless", "benign"...) and definitive-diagnosis wording; always adds standard limitations and "see a clinician"; escalates when suspicious, urgent, providers disagree, or confidence is low.
- Traceability: provider, model version, prompt hash, pipeline/prompt version, latency and structured response stored per run.
- Poor-quality or unscanned images are never sent for analysis.

## Still draft / unverified
Prompt text, safety phrase lists, quality thresholds and all user-facing safety wording are drafts that need clinical approval. Quality thresholds are uncalibrated heuristics.
