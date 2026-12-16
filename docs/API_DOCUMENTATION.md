# API Documentation
Interactive docs: `/docs` (Swagger) when the API runs.
Implemented: `GET /health/live`, `GET /health/ready` (503 when the database is unreachable).
Error shape: `{"error": {"code", "message", "request_id", "details?"}}`. Every response carries `x-request-id`.
All other endpoints are planned per phase.

## Phase 3 endpoints
Auth uses an HttpOnly, SameSite=Lax session cookie (`Secure` outside development). Every non-GET request must send header `X-Requested-With: aakaro-web` (CSRF defence); the browser app must also fetch with `credentials: "include"`.
| Method + path | Notes |
|---|---|
| POST /auth/register | Creates a PATIENT, signs in. 409 if email exists. Password 10-128 chars. Rate limited |
| POST /auth/login | 401 generic error; account locks 15 min after 5 failures (423). Rate limited |
| POST /auth/logout | Revokes the session (204) |
| GET /auth/me | Current user + roles |
| POST /auth/password-reset/request | Always 202 (no account enumeration) |
| POST /auth/password-reset/confirm | Token + new password; single use; revokes all sessions |
| GET /consent/notices | Public; purposes, versions, draft texts |
| GET /consent/me | Current consent status per purpose |
| POST /consent | Grant `{purpose}` under the current notice version |
| POST /consent/withdraw | Withdraw `{purpose}` |
| POST /me/deletion-request | Records the request + audit event (erasure itself is Phase 7) |

Role guard for later phases: `Depends(require_roles("specialist"))` in `app/api/deps.py`.

## Phase 4 endpoints (all require sign-in and `X-Requested-With: aakaro-web`; cases are visible to their owner only, others get 404)
| Method + path | Notes |
|---|---|
| POST /cases/free | `{client_request_id?}`; needs valid `image_processing` consent (403 otherwise); repeating the same client_request_id returns the same case |
| GET /cases, GET /cases/{id} | Case status, images (quality notes), `result_available`, `failure_code` |
| POST /cases/{id}/images | multipart `file` + `modality` (oral_photo / intraoral_xray / opg). 415 wrong type, 422 unreadable/too many pixels, 413 too large. Same file twice returns the same image |
| GET /cases/{id}/images/{image_id}/file | Authenticated owner-only download, `Cache-Control: private, no-store`, audited |
| POST /cases/{id}/analyze | 202; starts a background job; repeating does not create a second job; 422 `no_usable_images` if nothing is clear/scanned |
| GET /cases/{id}/result | Preliminary result, 404 until ready |
Free case states: DRAFT -> UPLOADED -> AI_PROCESSING -> AI_COMPLETED | AI_FAILED (retry allowed).

## Phase 5 endpoints
| Method + path | Notes |
|---|---|
| GET /paid/offer | Public. `available=false` until a price is configured |
| POST /paid/cases | `{whatsapp_number (+E.164), email, clinical_question (10-2000 chars), client_request_id?}`; needs `specialist_review` consent; 503 if no price |
| (existing) POST /cases/{id}/images | Works for paid cases too |
| POST /paid/cases/{id}/checkout | Creates (or returns the existing) order; 409 if no images / wrong state |
| POST /paid/cases/{id}/cancel | DRAFT/UPLOADED/PAYMENT_PENDING/PAYMENT_FAILED only |
| POST /payments/webhook/{provider} | Provider-called, no cookie. Header `X-Sandbox-Signature` (HMAC-SHA256 of the raw body) for the sandbox. 400 on a bad signature. Returns processed / duplicate / ignored / rejected |
| POST /paid/dev/simulate-payment | Development only; `{order_id, outcome: paid|failed}` |
`GET /cases/{id}` now includes `payment_status`.
