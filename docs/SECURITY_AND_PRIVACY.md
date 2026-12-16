# Security and Privacy
Implemented in Phase 1: env-based config, secrets excluded from git, request IDs, JSON logs with redaction of sensitive keys, restricted CORS, no internals in error responses.
Planned: encryption at rest/in transit, RBAC, MFA, secure sessions, upload validation + malware scan, rate limiting, CSRF, IDOR protection, SSRF protection, audit logs, retention/deletion, backups, dependency scanning.
Legal, privacy and regulatory review (Indian privacy, telemedicine, medical-device software) required before public clinical operation.

## Added in Phase 3
Argon2id password hashing; server-side revocable sessions (token hash only); HttpOnly + SameSite cookies; CSRF header check; account lockout; generic login/reset responses; timing-equalised unknown-user login; in-memory rate limiting (single process; move to Redis before multi-instance); audit events for register/login/lock/reset/consent/deletion; role checks via `require_roles`; public registration can only create patients.
Known gaps: no email verification; registration reveals whether an email exists (409); MFA for specialists/admins is Phase 6; password-reset email has no real provider (dev logs the token only when APP_ENV=development); consent texts are unreviewed drafts.

## Added in Phase 4
Content-based file type check (not filename/header), decode check, pixel cap, size cap, per-case image cap, duplicate-file handling, unguessable storage keys, owner-only access with 404 on other users' cases (IDOR), audited image views, consent re-checked on every upload/analysis, upload and analyse rate limits, CORS now allows `X-Requested-With`.
Known gaps: **no malware scanner is wired in** (scan status stays `pending`; outside development pending files are not analysed, so the free flow only runs in development until a scanner exists); storage is local disk (development only; no encryption at rest or signed URLs); EXIF metadata (e.g. GPS) is kept in stored originals and recorded as a flag; rate limiter is in-memory; analysis runs as a FastAPI background task, not a durable queue.

## Added in Phase 5
HMAC-verified webhooks (constant-time compare), rejected webhooks audited without storing the payload, idempotent event handling, amount/currency checks, duplicate-payment protection, owner-only checkout (404 for others), price never taken from the client, payment events keep whitelisted fields only (no card data ever touches this app), separate consent for specialist review.
Known gaps: no real gateway adapter or IP allow-listing of the provider; no webhook rate limit; contact details (WhatsApp/email) are stored unencrypted in the database (OPEN_DECISIONS 17); the sandbox provider is refused outside development.
