# Payment Workflow (Phase 5: built against a SANDBOX provider only)
## Flow (follows the master prompt: upload first, then pay, because the fee can be per image)
1. `POST /paid/cases` (consent `specialist_review`, WhatsApp, email, question) -> case DRAFT.
2. `POST /cases/{id}/images` -> UPLOADED (poor-quality images are flagged but allowed; a specialist can judge them).
3. `POST /paid/cases/{id}/checkout` -> server computes the amount from `system_configuration`, creates a Payment + provider order -> PAYMENT_PENDING. Repeating returns the same live order. Images are locked.
4. Provider calls `POST /payments/webhook/{provider}`. Signature verified; event applied once (unique provider + event id); amount and currency must match; only then PAYMENT_CONFIRMED -> SPECIALIST_QUEUE.
5. The browser polls `GET /cases/{id}`; it never decides that payment succeeded.

## Case states (paid)
DRAFT -> UPLOADED -> PAYMENT_PENDING -> PAYMENT_CONFIRMED -> SPECIALIST_QUEUE -> ASSIGNED -> IN_REVIEW <-> AWAITING_INFORMATION -> COMPLETED -> CLOSED. Side exits: PAYMENT_FAILED (retry allowed), CANCELLED, EXPIRED, REFUNDED. Defined in `services/case_state.py`; ASSIGNED onward are used from Phase 6.

## Safeguards implemented
Server-side order creation; signed webhooks; idempotent events; duplicate/late payments become `refund_pending` instead of double-confirming; amount mismatch rejected; failed, pending, cancelled, expired and refund statuses; reconciliation (`reconcile_pending`) and expiry (`expire_stale`) functions; webhook payloads stored as whitelisted fields only; price comes from config, never code.

## Price
Stored as `paid_opinion_price` = `{"amount_minor", "currency", "unit": "image"|"case"}` via `scripts/set_config.py` (admin UI in Phase 7). If unset the paid flow reports "not available". The owner must approve the amount and whether it is per image or per case (OPEN_DECISIONS 4).

## Not done
A real gateway adapter (needs provider choice + sandbox testing); refund initiation (admin, Phase 7); scheduled expiry/reconciliation (worker, Phase 9); payment-failure notifications (Phase 9); receipts/invoices; GST handling.
The dev-only `/paid/dev/simulate-payment` endpoint exists only when APP_ENV=development with the sandbox provider.
