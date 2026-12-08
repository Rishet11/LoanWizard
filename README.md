---
title: LoanWizard Web
sdk: docker
app_port: 3000
---

# LoanWizard

[![CI](https://github.com/Rishet11/LoanWizard/actions/workflows/ci.yml/badge.svg)](https://github.com/Rishet11/LoanWizard/actions/workflows/ci.yml)

A prototype for testing a video-first loan application flow for India.

[Open the public web demo](https://rishet11-loanwizard-web.hf.space/)

The public demo replays scripted perception events and returns a mock offer.

There is currently no public ML endpoint. Run the ML service locally to inspect or test the
scoring pipeline.

## What is in the repository

| Component | Location | Current scope |
| --- | --- | --- |
| Web application | `apps/web/` | Interview flow, offer screen, admin views, consent, and decision replay |
| ML service | `apps/ml-service/` | Risk and fraud scoring, policy checks, reason codes, fairness reports, and drift routes |
| Browser perception | `packages/perception/` | Speech input, liveness signals, age estimation, OCR hooks, and device signals |
| Shared contracts | `packages/contracts/` | Types and validation shared by the browser and service |

The public demo and the local ML path are intentionally separate:

- Hosted web demo: scripted perception and mock offer
- Local web mode: webcam and microphone path with `NEXT_PUBLIC_USE_MOCK_PERCEPTION=false`
- Local ML mode: FastAPI and committed model artifacts with `NEXT_PUBLIC_ML_MODE=real`
- Bureau data: mocked behind an adapter because live bureau access requires commercial
  credentials

## Application flow

1. The applicant reviews consent information and starts a session.
2. The interview fills form fields from speech and collects browser perception signals.
3. The policy engine checks hard eligibility rules.
4. Risk and fraud models score the submitted features.
5. The offer builder calculates amount, rate, tenure, and EMI.
6. The service returns reason codes and stores a frozen input snapshot for replay.

```text
Browser perception
       |
       v
Next.js application
       |
       v
FastAPI scoring service
       |
       +--> policy checks
       +--> risk and fraud models
       +--> offer and reason codes
       |
       v
PostgreSQL audit records and decision snapshots
```

## Scoring models

The Keras models train on synthetic data. A formula generates the risk score targets, and
rules generate the fraud labels. See the [model card](apps/ml-service/MODEL_CARD.md) for the
label definitions, evaluation steps, and limits.

## Quick start

Requirements: Node 18 or newer, pnpm 8, Python 3.11, and Docker or a local
PostgreSQL 16 instance.

```bash
# Install JavaScript dependencies
pnpm install

# Start PostgreSQL and the ML service
docker compose up -d

# Create the web database tables
cd apps/web
DATABASE_URL=postgresql://loan:loan@localhost:5432/loan pnpm exec prisma db push
cd ../..

# Start the web application
pnpm --filter @loan-wizard/web dev
```

Open [http://localhost:3000](http://localhost:3000).

### Run the ML service without Docker

```bash
cd apps/ml-service
python -m venv .venv
source .venv/bin/activate
pip install -e .

DATABASE_URL=postgresql://loan:loan@localhost:5432/loan \
  uvicorn app.main:app --port 8000
```

### Configure the web application

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | none | PostgreSQL connection string |
| `ML_SERVICE_URL` | `http://localhost:8000` | FastAPI service URL |
| `NEXT_PUBLIC_ML_MODE` | `mock` | Set to `real` to call the configured ML service |
| `NEXT_PUBLIC_USE_MOCK_PERCEPTION` | `true` | Set to `false` to use webcam and microphone input |
| `NEXT_PUBLIC_TRANSCRIBE_URL` | none | Optional server-side Whisper fallback URL |
| `ADMIN_PASSWORD` | none | Required for hosted admin routes |

The ML service also supports `PERSONA_STRATEGY`, `USE_MOCK_BUREAU`,
`ENABLE_GEMINI_FALLBACK`, and `CORS_ALLOWED_ORIGINS`.

## Tests and checks

```bash
# Web and shared TypeScript
pnpm typecheck
pnpm build

# Browser perception
pnpm --filter @loan-wizard/perception test

# ML service
cd apps/ml-service
pip install -e '.[dev]'
pytest
```

## Compliance posture

LoanWizard contains prototype controls inspired by Indian digital-lending requirements. It is
not a certified Video-KYC system and has not received legal, lender, security, or regulatory
approval.

| Area | Prototype implementation |
| --- | --- |
| Consent | Plain-language disclosure and consent capture before sensitive inputs |
| Data deletion | A right-to-forget route that deletes a session record |
| Explainability | Weighted reason codes and a plain-language offer explanation |
| Auditability | Model versions, decision snapshots, and replay support |
| Fairness monitoring | Cohort report and feature-drift routes in the ML service |
| Borrower-flow example | A downloadable prototype offer summary and an illustrative cooling-off value |

A production rollout would still require identity-provider integration, lender policy review,
security testing, privacy review, record-retention controls, monitoring, and regulatory sign-off.

## Known limitations

- The hosted demo does not prove the Keras scoring path because it returns a mock offer.
- The public ML Space previously referenced by this repository is unavailable.
- Bureau pulls use deterministic mock data.
- Browser speech recognition works best in Chrome. Server-side Whisper is optional and disabled
  by default.
- Age estimation falls back to a placeholder if the browser model cannot load.
- Camera, OCR, fraud, and liveness signals in a prototype are not sufficient for production
  identity verification.

## Documentation

- [Technical write-up](docs/technical-documentation.pdf)
- [Presentation deck](docs/presentation-deck.pdf)
- [Current architecture](docs/architecture-current.pdf)
- [Target architecture](docs/architecture-target.pdf)
- [Reviewer questions](docs/hackathon/QNA.md)
- [Deployment runbook](docs/DEPLOYMENT.md)
- [Submission notes](docs/hackathon/SUBMISSION.md)

The PDFs in `docs/` are generated from the HTML sources in `docs/src/`.
