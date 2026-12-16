# Development Progress
## Phase 1: Foundation: scaffolded, NOT yet verified
Created: repo structure, .env.example, dev docker-compose, FastAPI shell (config, JSON logging, errors, request IDs, CORS, health endpoints), SQLAlchemy base, Alembic setup (no tables), Next.js shell with Tailwind, README, documentation set.
Created the combined inspection, requirements, architecture, sequence and stop-gate report in `docs/PHASE_1_FOUNDATION_REPORT.md`.
Not verified: dependencies were not installed and tests were not run (no network in the build environment). Run `pytest` and `npm run typecheck` locally first.
Not done: shadcn/ui init (Phase 2), Celery/RQ wiring, CI.
## Phase 2: Public website: built, NOT yet verified
Built: shared layout (header with no-JS mobile menu, footer, skip link), reusable components (Page, Section, Draft, Disclaimer, LinkButton, Faq), and 10 pages: Home, About, How it works, Free AI opinion, Paid specialist opinion, Contact, FAQ, Privacy, Terms, Medical limitations.
Rules kept: no fake doctors/testimonials/statistics; price not shown (not hard-coded); upload/start-case buttons are visibly disabled with an explanation; contact details and legal text are marked Draft/placeholder.
Not verified: `npm install`, `typecheck`, `build` and visual/responsive/accessibility checks were not run (no network).
Not done: shadcn/ui (plain Tailwind components used; add later only if needed), logo/branding assets, legal-reviewed copy, chat assistant (planned for Phase 5, see OPEN_DECISIONS 12-14).
## Phase 3: DB, auth, consent: written, NOT yet verified
Built: 20 SQLAlchemy models (all 18 required entities + auth_sessions + password_reset_tokens), registration/login/logout/me, password reset, lockout, rate limiting, CSRF header, RBAC dependency, audit service, versioned consent log + API, deletion-request endpoint, `scripts/create_user.py` for specialist/admin accounts, pytest suite (SQLite, 14 tests).
Not verified: nothing has been executed (no dependencies in the sandbox). Run `pytest` first.
Not done: Alembic migration file (generate with autogenerate, see DATABASE_SCHEMA.md), web login/register/consent pages, MFA (Phase 6), email provider, admin user-management UI (Phase 7).
## Phase 4: Free AI opinion: written, NOT yet verified
Backend: storage + scanner interfaces (local/disabled adapters only), image validation + quality heuristics, free-case state machine, consent-gated case/upload/analyze/result APIs, AI orchestration (adapter interface, mock adapter, schema validation, reconcile, safety layer, traceability), background job, ~25 new tests. Frontend: sign-in and register pages, consent step, upload with per-file progress and retry, polling, result view that shows a red notice for mock output.
Not verified: nothing has been run (no network/deps in the sandbox). Run `pytest`, `npm run typecheck`, `npm run build`, then try the flow by hand.
Not done: any real AI provider adapter, S3-compatible storage, malware scanner, durable queue worker, PDF/download of the free result (OPEN_DECISIONS 3), result history page, accessibility/mobile testing.
## Phase 5: Paid specialist opinion + payment: written, NOT yet verified
Backend: paid intake API, `specialist_review` consent, paid state machine, DB-configured price (no hard-coded fee), payment provider interface + SANDBOX provider, checkout, signed idempotent webhook handling, amount checks, duplicate/late payment -> refund_pending, cancel, expiry + reconciliation functions, `scripts/set_config.py`, 11 new tests. Frontend: guided (scripted) assistant that collects consent, WhatsApp, email, question, images, shows the total, runs a sandbox payment, polls case status, and shows the case reference + response time (if configured).
Not verified: nothing has been run. No schema change this phase (no new migration needed beyond the initial one).
Not done: real gateway adapter, refund initiation, scheduled expiry/reconciliation, specialist assignment (Phase 6), payment/receipt notifications (Phase 9), free-form FAQ answers in the assistant, "my cases" page.
## Phase 6: Specialist Corner: written, NOT yet verified
Built: specialist verification gates, role-gated specialist inbox, admin assignment, review start, draft opinions and immutable submission, existing paid case state transitions, assigned-case access and audit events.
Not verified: API tests, database migration, MFA and specialist credential workflow.
Not done: specialist MFA, formal credentials review and production specialist onboarding.
## Phase 7: Administration: written, NOT yet verified
Built: admin user list, specialist verification/rejection/suspension, case assignment, paid-price configuration and operational statistics.
Not verified: role gates and audit behavior need integration tests.
Not done: retention/deletion execution, full user-management UI, case search and formal admin controls.
## Phase 8: Report generation: written, NOT yet verified
Built: versioned specialist report model integration, local development PDF generation, report listing and authenticated download, report access audit events.
Not verified: PDF rendering, signed/expiring access and production storage.
Not done: AI preliminary PDF, real PDF rendering library, report notifications and production signed URLs.
## Phase 9: Notifications: written, NOT yet verified
Built: notification model integration, in-app notification listing and event queuing for assignment/report completion.
Not verified: delivery workers and provider adapters.
Not done: approved WhatsApp delivery, email adapter, retries, delivered status reconciliation and scheduled jobs.
