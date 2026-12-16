# AaKaro AI

AI-assisted oral image opinion and specialist consultation platform (Oral Pathology).
Concept proposed by Dr Abhishek Bhadranna. Source reference: `AaKaro_AI_Technical.pdf`.

> AI-generated information is preliminary and does not replace examination or professional medical advice.
> This repository is under development. It is not a validated diagnostic product and is not cleared for clinical use.

## Status
Phases 1-5 are written but unverified (see docs/DEVELOPMENT_PROGRESS.md). See `docs/DEVELOPMENT_PROGRESS.md` and `PROJECT_CONTEXT_FOR_AI.md`.

## Prerequisites
Node 20+, Python 3.11+, Docker (for local Postgres/Redis/MinIO).

## Local setup
```bash
cp .env.example .env            # then replace every CHANGE_ME
docker compose -f infra/docker-compose.dev.yml --env-file .env up -d

# API
cd services/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
pytest                          # health tests

# Web (new terminal)
cd apps/web
cp .env.example .env.local
npm install && npm run dev      # http://localhost:3000
```
Health checks: `GET /health/live`, `GET /health/ready` (checks the database).

Migrations: `cd services/api && alembic revision --autogenerate -m "msg" && alembic upgrade head`
(no tables exist until Phase 3).

## Layout
`apps/web` Next.js UI · `services/api` FastAPI · `services/worker` queue workers (placeholder) ·
`packages/contracts` shared types (placeholder) · `infra` dev infrastructure · `docs` documentation.
