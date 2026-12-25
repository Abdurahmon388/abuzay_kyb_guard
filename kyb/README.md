# Abuzay KYB & Antifraud Guard API

FinTech business onboarding (KYB), sanctions screening, risk scoring, and immutable audit logging REST API built with Python, Django, Django REST Framework, and `rapidfuzz`.

## Key Features
- **Idempotency-Key Protection:** Prevents duplicate onboarding applications on retried POST requests.
- **Sanctions Fuzzy Matching:** Screens company and owner names against sanctioned entities using `rapidfuzz.fuzz.token_sort_ratio`.
- **Risk Scoring Engine:** Scores applications based on sanctions similarity, high-risk jurisdictions, and turnover anomalies inside `transaction.atomic()`.
- **Compliance Workflow:** Automatically routes applications to `APPROVED`, `MANUAL_REVIEW`, or `REJECTED` with a manual decision endpoint for compliance officers.
- **Immutable Audit Logs:** Append-only `AuditLog` model tracking every lifecycle event (update and delete blocked).
- **OpenAPI / Swagger UI:** Auto-generated interactive documentation via `drf-spectacular`.

## API Endpoints
- `POST /api/v1/kyb/applications/` — Submit a new KYB application (`Idempotency-Key` header required)
- `GET /api/v1/kyb/applications/{id}/` — Retrieve application status and screening results
- `PATCH /api/v1/kyb/applications/{id}/decision/` — Manual compliance decision for `MANUAL_REVIEW` apps
- `GET /api/v1/kyb/applications/{id}/audit-logs/` — View immutable audit trail
- `GET /api/docs/` — Swagger UI

## Local Setup
```bash
python -m venv venv
venv\Scripts\activate
pip install django djangorestframework psycopg2-binary drf-spectacular rapidfuzz
python manage.py migrate
python manage.py seed_sanctions
python manage.py runserver