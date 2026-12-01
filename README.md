# DentalAI v0.2.0 — Sprint 2
Synthetic data only. Not approved for clinical use or public deployment.
## Start
Use a fresh Docker Compose project/database (Sprint 1 data is not migrated).
Copy `.env.example` to `.env` and replace both values with distinct random hex strings (`openssl rand -hex 32`).
Run `docker compose -p dentalai-sprint2 up --build` and open http://localhost:3000.
Register a fictional clinic and use fictional patients only.
## Features
Clinic registration, scrypt passwords, opaque hashed session tokens, logout, owner-created staff, tenant-scoped patient CRUD/search/archive/restore, audit API. PostgreSQL forced RLS on patient and audit tables, non-superuser application database role. Same-origin API proxy and mutation origin checks. One clinic per account; global unique email. Search capped at 200.
## Tests
Run `docker compose -p dentalai-sprint2 run --rm -e DATABASE_URL=sqlite:///./test-dental-v2.db api pytest -q` for application-level tests. Do not run tests against a real database. SQLite tests do not verify PostgreSQL RLS.
## Release blockers
No MFA, password reset, email verification, staff invitation/revocation, password change, login throttling, clinical record module, read-access auditing, migration tooling or production deployment. Staff passwords are owner-created; use only synthetic accounts. RLS policies are initialized at startup by the table owner; separate migration and runtime roles before production. Verify PostgreSQL isolation, browser flows and dependency security. HTTPS, secure cookies, secrets management, backup, BAAs, HIPAA risk assessment and regulatory review required before real patient data. No AI diagnosis.

## v0.3.0 — optional AI research
Existing Sprint 2 features retained. Default AI disabled. No real patient inputs accepted by research endpoint; only three fixed fictional case IDs. Claude Free is a manual designer workflow, not an API. DeepSeek is used for both reasoning and critique (not independent clinical validation). MedGemma is an interface stub only.
Use the same Compose project name as Sprint 2 to retain its development database:
```
docker compose -p dentalai-sprint2 -f compose.yaml -f compose.ai.yaml up -d --build
docker compose -p dentalai-sprint2 -f compose.yaml -f compose.ai.yaml exec ollama ollama pull deepseek-r1:8b
```
Sign in as owner or dentist. From the browser console on localhost:3000, use the existing same-origin API proxy:
```
fetch('/api/research/review',{method:'POST',headers:{'Content-Type':'application/json','x-dental-request':'1'},body:JSON.stringify({case_id:'caries_demo'})}).then(r=>r.json()).then(console.log)
```
Research output is not persisted. No automatic clinical actions. Safety warnings are deterministic but do not validate generated text. No public deployment. Existing Sprint 2 release blockers remain. Run pytest in the API container with a fresh SQLite test database as described above. LangGraph and live Ollama execution were not verified in the generation environment.

## v0.4.0 office management (synthetic data only)
Use the existing Compose project name and database credentials; back up before upgrading. New tables are created at startup; no existing columns are changed. No migration framework is included. The existing AI overlay and synthetic research cases are unchanged.
Open the patient profile and calendar panel after login. Allergy JSON example: `[{"allergen":"Demo","reaction":"Demo","severity":"unknown"}]`. Medication JSON example: `[{"name":"Demo","dosage":"Demo","frequency":"Demo"}]`. Empty arrays mean no entries recorded, not confirmed absence.
Calendar uses browser local time, stores UTC, supports daily agenda and appointment status changes. Provider/chair assignment, conflict prevention, recurring bookings and reminders are not implemented. Clinic owners can create, list and revoke staff accounts in the Staff accounts panel. Revocation disables sign-in and removes existing sessions. Revoked accounts remain visible in the roster. Login and registration throttles are process-local; use a shared limiter and trusted proxy configuration before deployment. MFA, password recovery, email verification, secure cloud deployment, PostgreSQL integration and mobile testing remain pending. Never use real patient data.
See docs/CLAUDE-v4.md for design handoff. Run pytest in backend with a disposable SQLite DATABASE_URL; tests drop tables. Never point tests at an existing database.
