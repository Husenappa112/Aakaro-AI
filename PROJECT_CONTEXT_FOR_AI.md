# PROJECT_CONTEXT_FOR_AI
## What it is
AaKaro AI: AI-assisted oral image opinion + paid specialist consultation (Oral Pathology). Concept by Dr Abhishek Bhadranna. Source: AaKaro_AI_Technical.pdf (see docs/SOURCE_REQUIREMENTS_MAPPING.md). Commercial healthcare project, not a demo. Not clinically validated.
## Stack
Next.js 14 / React / TypeScript / Tailwind (shadcn/ui planned) · FastAPI / Pydantic / SQLAlchemy 2 / Alembic · PostgreSQL · private S3-compatible storage · Redis + Celery/RQ · provider-independent AI layer · payment, WhatsApp, email adapters.
## Repository
apps/web, services/api (app/{api,core,db,models,schemas,services,repositories,integrations}, migrations, tests), services/worker (placeholder), packages/contracts (placeholder), infra/docker-compose.dev.yml, docs/.
## Status
Done (both unverified, see DEVELOPMENT_PROGRESS.md): Phase 1 scaffold; Phase 2 public website (10 pages); Phase 3 DB models + auth + consent APIs (no migration file yet). Phase 4 free AI opinion (mock provider only; unverified). Phase 5 paid flow + sandbox payment (unverified). Not done: Phases 6-9.
## Database / API
20 models in services/api/app/models (docs/DATABASE_SCHEMA.md); migration not yet generated. API: /health/*, /auth/*, /consent/*, /me/deletion-request (docs/API_DOCUMENTATION.md). Auth = session cookie + X-Requested-With header; roles patient/specialist/admin; `require_roles` in app/api/deps.py; consent check helper `has_valid_consent` in app/services/consent.py (must be called before any upload/AI processing).
## Free AI flow (Phase 4)
Code: app/api/cases.py, app/services/{cases,images,case_state}.py, app/ai/*, app/integrations/{storage,scanner}.py. Web: apps/web/features/free-opinion, components/AuthForm.tsx, lib/api.ts. Only mock AI exists; live mode fails by design until adapters are written. Storage is local-disk and development-only; no malware scanner, so analysis outside development is blocked on purpose.
## Paid flow (Phase 5)
Code: app/api/{paid,payments}.py, app/services/{payments,config}.py, app/integrations/payments.py, case_state.PAID_TRANSITIONS. Web: apps/web/features/paid-opinion/PaidFlow.tsx. Price lives in system_configuration (key paid_opinion_price) and is set with scripts/set_config.py; with no price the flow says "not available". Only SandboxProvider exists (development only). Only a verified webhook (or provider status lookup) can move a case to SPECIALIST_QUEUE.
## AI provider config
`AI_MODE=mock` default; keys in env only (GEMINI_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY, all empty). Mock output must be labelled synthetic.
## Environment variables
See .env.example.
## Decisions made
Stack above; price configurable; AI never overwrites specialist opinion; free flow independent of paid flow.
## Decisions pending
See docs/OPEN_DECISIONS.md (name, provider count, price basis, free-result delivery, etc.).
## Known issues
Phase 1 untested; web has no shadcn yet.
## Chatbot requirement
User wants a chat assistant when the paid specialist opinion is chosen. Scope pending (OPEN_DECISIONS 12). Plan: rule-based guided intake in Phase 5; never diagnoses.
## Exact next task
1) Locally verify everything (pytest; alembic autogenerate + upgrade; npm typecheck/build; manual free + paid sandbox flows). To try paid: set PAYMENT_WEBHOOK_SECRET in .env, then `python ../../scripts/set_config.py price --minor <test amount> --unit image`. 2) Phase 6 (Specialist Corner): MFA, specialist auth + verification gate, inbox of SPECIALIST_QUEUE cases, assignment, case workspace, versioned opinions (immutable once submitted), audit trail. Reuse require_roles('specialist') and the paid state machine (ASSIGNED, IN_REVIEW, AWAITING_INFORMATION, COMPLETED).