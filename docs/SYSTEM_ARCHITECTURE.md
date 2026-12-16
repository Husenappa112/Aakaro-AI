# System Architecture
Clients (user web, specialist portal, admin console; one Next.js app, role-based) -> FastAPI backend (auth, case orchestration) -> PostgreSQL (cases, audit), private S3-compatible storage (images, PDFs), Redis queue + workers (AI, PDF, notifications), integration adapters (AI, payment, WhatsApp, email).
Rules: integrations sit behind interfaces; clinical workflow logic never imports a vendor SDK directly; secrets only in backend env; images never stored in PostgreSQL.
Implemented in Phase 1: web shell, API shell, config, logging, error handling, health endpoints, Alembic setup, dev infrastructure. Everything else is planned.
