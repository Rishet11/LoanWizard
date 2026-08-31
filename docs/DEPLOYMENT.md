# Deployment runbook

The [public web demo](https://rishet11-loanwizard-web.hf.space/) runs the scripted
perception path and returns a mock offer. It does not call the Keras service.

The ML Space previously linked from this repository is unavailable as of 31 August 2026.
There is no current public ML endpoint. Use the local instructions below or deploy a new ML
Space before switching the web application to `NEXT_PUBLIC_ML_MODE=real`.

## Local verification

Start PostgreSQL and the ML service:

```bash
docker compose up -d
```

Check the service:

```bash
curl http://localhost:8000/health
open http://localhost:8000/docs
```

Sample offer request:

```bash
curl -X POST http://localhost:8000/offer \
  -H 'content-type: application/json' \
  -d '{
    "session_id":"local-smoke",
    "tenant_id":"alpha",
    "form_data":{
      "name":"Rahul Sharma",
      "employment_type":"salaried",
      "monthly_income":85000,
      "loan_amount_requested":500000,
      "purpose":"home renovation",
      "declared_age":28
    },
    "cv_signals_summary":{
      "avg_age_estimate":29,
      "avg_liveness":0.94,
      "min_liveness":0.82,
      "face_present_ratio":1,
      "texture_score_avg":0.86
    },
    "transcript_snippets":["I work as a salaried software engineer"],
    "device_fingerprint":{
      "ua":"local smoke",
      "canvas_hash":"demo",
      "timezone":"Asia/Kolkata",
      "session_age_sec":120,
      "form_mutations":4,
      "transcript_length":500,
      "canvas_hash_cohort_size":1
    }
  }'
```

## Deploy a new hosted stack

The intended hosted setup uses two Hugging Face Docker Spaces and a managed Postgres
database.

### 1. PostgreSQL

Create a Postgres database and copy its pooled SSL connection string:

```bash
export DATABASE_URL='postgresql://...sslmode=require'
pnpm --filter @loan-wizard/web db:push
pnpm --filter @loan-wizard/web seed
```

Do not commit the connection string. Add it through the hosting provider's secret manager.

### 2. ML Space

Create a Docker Space and deploy `apps/ml-service/`. Its Space config uses port 8000.

Set these secrets or variables:

```bash
DATABASE_URL=postgresql://...sslmode=require
USE_MOCK_BUREAU=true
PERSONA_STRATEGY=rules_first
ENABLE_GEMINI_FALLBACK=false
```

After deployment, verify the actual host before publishing it:

```bash
curl https://<ml-space-host>/health
curl https://<ml-space-host>/docs
curl https://<ml-space-host>/fairness/report
curl https://<ml-space-host>/drift/monthly_income/baseline
```

### 3. Web Space

Create a separate Docker Space from the repository root. The root `Dockerfile` serves the
Next.js application on port 3000.

For the reliable scripted demo:

```bash
DATABASE_URL=postgresql://...sslmode=require
ML_SERVICE_URL=https://<verified-ml-space-host>
NEXT_PUBLIC_ML_MODE=mock
NEXT_PUBLIC_USE_MOCK_PERCEPTION=true
ADMIN_PASSWORD=<strong-secret>
```

For a real hosted ML call, first smoke-test the ML Space, then change
`NEXT_PUBLIC_ML_MODE=real` and test a complete session.

## Public smoke test

1. Open the landing page.
2. Start a session.
3. Confirm the scripted interview fills the form without camera permission.
4. Confirm the processing page returns the labeled mock offer.
5. Accept the offer and download the Key Fact Statement.
6. Sign in to `/admin` and inspect sessions, fairness, drift, and replay.

## Operating notes

- Hugging Face Space storage is ephemeral by default. Use managed Postgres for records that
  must survive restarts.
- Keep the ML service private or authenticated if it handles real applicant data.
- Review CORS, rate limits, access control, retention, logging, encryption, and incident
  response before any production deployment.
- `ADMIN_PASSWORD` is a demo control, not a complete production authentication system.
