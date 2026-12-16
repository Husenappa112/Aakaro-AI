# Phase 1 Foundation Report

## 1. Repository inspection

AaKaro AI is a monorepo-style application containing:

- `apps/web`: Next.js 14, React 18, TypeScript and Tailwind CSS.
- `services/api`: FastAPI, Pydantic settings, SQLAlchemy, Alembic and multipart image support.
- `services/worker`: placeholder for future background workers.
- `packages/contracts`: placeholder for shared contracts.
- `infra`: local Docker Compose development infrastructure.
- `docs`: product, architecture, database, security and development documentation.
- `scripts`: user creation and system-configuration utilities.
- `tests`: repository-level test material.

The implementation currently extends through the paid-opinion workflow. The public pages, database/auth/consent APIs, free-opinion flow and paid sandbox flow have been written, but the repository status is explicitly unverified. Specialist Corner, admin workflows, reports and notifications are not implemented.

### Repository rules observed

- The public website does not present clinical information as a diagnosis.
- The paid price is configuration-backed rather than hard-coded.
- Mock AI output is identified as synthetic.
- Local storage is development-only.
- Real AI, real payment, production object storage and production malware scanning are not considered implemented.
- External integrations are separated behind service and adapter boundaries.

### Current verification gaps

- No migration file has been generated or applied.
- Docker infrastructure was not running in the current environment.
- FastAPI could not start because the environment only has Python 3.14, while the repository documents Python 3.11+.
- The web dependency install completed and Next.js responded successfully on the free development port.
- The API test suite and database-backed flows have not been executed end-to-end.

## 2. Requirements checklist

| Area | Requirement | Status |
|---|---|---|
| Public website | Public responsive Next.js pages and shared layout | Written; visual/build verification pending |
| Free opinion | Consent, upload, validation, mock AI analysis and result | Written; execution pending |
| Paid opinion | Intake, configurable price, sandbox checkout and paid state machine | Written; execution pending |
| Authentication | Registration, login, logout, session cookie, RBAC and lockout | Written; migration/test verification pending |
| Consent | Versioned consent records and consent-check enforcement | Written; execution pending |
| Database | SQLAlchemy models and Alembic setup | Written; migration generation pending |
| Storage | Development local-storage adapter | Written; production storage pending |
| AI | Provider-independent orchestration and mock adapter | Written; real providers pending |
| Payment | Interface and development sandbox adapter | Written; real gateway pending |
| Specialist | Inbox, assignment, review workspace and opinions | Not started |
| Admin | User/specialist/configuration/case administration | Not started |
| Reports | Versioned AI/specialist PDF reports | Not started |
| Notifications | WhatsApp and email adapters/workflows | Not started |
| Security | Secrets in environment variables, CSRF header, audit and deletion request | Partial; formal verification and review pending |
| Clinical safety | Non-diagnostic wording and mock-result warnings | Partial; clinical/legal review pending |

## 3. Architecture proposal

The repository should retain the existing modular architecture:

```text
Browser
  -> Next.js web application
  -> FastAPI REST API
      -> Pydantic schemas
      -> application services
      -> repositories
      -> SQLAlchemy models
      -> PostgreSQL

Background work
  -> Redis/RQ or Celery
  -> AI orchestration
  -> PDF generation
  -> notification delivery

External adapters
  -> AI providers
  -> payment providers
  -> object storage
  -> malware scanning
  -> WhatsApp/email
```

Rules:

1. Clinical workflow state machines must remain independent of vendor SDKs.
2. The API must validate consent before upload or AI processing.
3. Images and reports must not be stored in PostgreSQL.
4. Use short-lived signed URLs for private image/report access.
5. Use database transactions and idempotency for payment and case transitions.
6. AI output must remain separate from specialist opinions and must not overwrite human findings.
7. Secrets and provider credentials must remain in backend environment variables.
8. Development, staging and production must use separate configuration and storage namespaces.

## 4. Folder structure

```text
aakaro-ai/
  apps/web/
    app/
    components/
    features/
    hooks/
    lib/
    public/
    services/
    types/
  services/
    api/
      app/api/
      app/core/
      app/db/
      app/models/
      app/schemas/
      app/services/
      app/repositories/
      app/integrations/
      migrations/
      tests/
    worker/
  packages/contracts/
  infra/
  scripts/
  tests/
  docs/
    architecture/
    requirements/
    database/
    ai/
    security/
    development/
```

## 5. Development sequence

1. Establish and verify the local foundation.
2. Complete public website quality checks and branding/legal review.
3. Generate and apply the database migration.
4. Run auth, consent, case and payment test suites.
5. Verify free and paid flows using synthetic data.
6. Implement the specialist inbox and review workflow.
7. Implement admin and specialist-management workflows.
8. Implement versioned AI and specialist PDF reports.
9. Implement WhatsApp/email notifications.
10. Complete security, privacy, data-retention and clinical-safety review.
11. Only then prepare staging deployment.

## 6. Open decisions and stop gates

The unresolved decisions are recorded in [OPEN_DECISIONS.md](OPEN_DECISIONS.md). The first implementation stop gates are:

- Confirm the final product name.
- Confirm MVP AI provider scope.
- Confirm price basis and approved value.
- Confirm response-time wording.
- Confirm account and consent requirements.
- Approve storage, malware scanning and metadata handling.
- Approve a payment provider and sandbox account.
- Approve WhatsApp, email and report-delivery behavior.
- Complete legal and clinical wording review.
- Obtain governance approval before sending patient images to external AI providers.

## 7. Immediate Phase 1 action list

- Use Python 3.11 for the API virtual environment.
- Start Docker Desktop and the local Postgres, Redis and MinIO services.
- Copy and configure local environment files without committing credentials.
- Generate the initial Alembic migration.
- Upgrade the database to the migration head.
- Run FastAPI health checks.
- Run API pytest suites.
- Run web type checking and build.
- Perform the free and sandbox paid flows with synthetic data.
