# Database Schema (Phase 3: models written; migration to be generated)
PostgreSQL via SQLAlchemy 2 models in `services/api/app/models/`. UUID primary keys, timezone-aware timestamps, CHECK constraints for status/role vocabularies, a naming convention for all constraints. Images are never stored in the DB; `case_images.storage_key` points to private object storage.

| Table | Purpose |
|---|---|
| users, user_roles | Accounts; roles patient / specialist / admin (a user may hold several) |
| specialist_profiles | Qualification, registration ref, verification_status (pending/verified/rejected/suspended) |
| auth_sessions | Server-side sessions (only a SHA-256 of the token is stored), revocable |
| password_reset_tokens | Single-use, expiring (hash only) |
| consent_records | Append-only consent log: purpose, notice_version, granted_at, withdrawn_at |
| cases | Free or paid case; status (state machine vocabulary); unique (user, client_request_id) blocks duplicate submits |
| case_images, image_metadata | Object-storage key, sha256, modality, quality + malware-scan status; unique (case, sha256) |
| ai_processing_runs | One per AI job; idempotency key; pipeline + prompt version; is_mock flag |
| ai_provider_responses | Per provider: model version, prompt hash, latency, structured response |
| ai_final_results | Reconciled preliminary result (observations, limitations, next steps, urgency, safety checks) |
| payments, payment_events | Amount in minor units from system config; idempotency key; unique (provider, event id) for webhooks |
| specialist_assignments | One ACTIVE assignment per case (partial unique index) |
| specialist_opinions | Versioned; submitted versions immutable (enforced in Phase 6 service) |
| generated_reports | Versioned AI / specialist PDFs (storage key + sha256) |
| notifications | Channel, event, status, attempts, provider message id |
| audit_events | Append-only audit trail |
| system_configuration | Runtime config (e.g. paid-opinion price); no secrets |

## Migration
The initial migration is generated against a real database (not possible in the build sandbox):
```
cd services/api
alembic revision --autogenerate -m "initial schema"
# review the file, then:
alembic upgrade head
```
Commit the generated file in `migrations/versions/`.

## Not yet enforced
Case status transitions (Phase 5 state machine), opinion immutability (Phase 6), field-level encryption of contact details (to decide).
