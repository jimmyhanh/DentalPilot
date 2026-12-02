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

## DentalPilot collaboration setup
See AGENTS.md, CLAUDE.md and docs/AI-CONTRIBUTIONS.md. CI runs on push and PR. Local DeepSeek review requires host Ollama and explicit safe-diff confirmation. Existing application branding is unchanged.


## DentalPilot v0.5.0
New workspace: select an active patient and load the chart. Owners/dentists can edit; assistants read; receptionists cannot access it. Save persists the entire chart, including Universal permanent teeth, six periodontal sites, examination notes and annotations on a fixed synthetic SVG illustration. No image upload, real radiograph interpretation or longitudinal examination history. Concurrent edits can overwrite each other. Existing tables are preserved; startup creates workspace_v5 and applies PostgreSQL RLS. Back up development database first. Continue using existing Compose project and credentials. Synthetic data only.

QA: full pytest run: 4 passed, 1 failed (LangGraph missing locally; dependency remains in requirements). PostgreSQL, Docker, browser and live AI not tested. No independent Claude/Codex/DeepSeek contribution or GitHub push occurred. See docs/CLAUDE-v5.md for designer handoff.

## v0.6.0 Vision research
Fixed geometric fixtures only, no upload. Select a synthetic patient and Vision provider `fixture` in the dashboard. YOLO/MONAI adapters deliberately return 503 until implemented. Optional MedGemma text-only research requires a locally served compatible Ollama model and backend environment VISION_MEDGEMMA_ENABLED=true and VISION_MEDGEMMA_MODEL=<installed model tag>; not image inference. Configure these in the API service environment if using Compose. No patient data sent to models. Review applies to entire research run, not a clinical diagnosis. Previous workspace snapshots are saved on replacement; GET /patients/{id}/workspace/history returns up to 100 snapshots. No signed records or stale-client conflict detection. New tables created at startup; back up development DB. Synthetic data only. No public deployment.


## v0.7 Mind
Owner/dentist-only `/mind/runs` POST/GET and `/mind/runs/{id}/review` POST.
Fixed fictional cases only; six deterministic specialty functions, LangGraph coordinator with explicitly labeled sequential fallback if dependency missing. Optional local DeepSeek critique requires `MIND_DEEPSEEK_ENABLED=true` in backend environment. No patient input or clinical action. Review accepts research only.
Workspace GET now returns revision; PUT must include current revision for existing records (legacy records start at 0). Missing revision allowed only for first save. Stale updates return 409; reload before editing. PostgreSQL row locks intended to serialize updates; not tested here. Login unknown-user timing hardened. No MFA, recovery, formal migrations, distributed rate limiting or signed records yet. Synthetic data only.


## v0.8 Treatment (synthetic only)
Owner configures catalog fees in integer USD cents. Owner/dentist creates immutable draft procedure snapshots and records review then consent/decline with notes. Consent is staff documentation, not a patient signature. Create a new plan for changes. Print selected plan using browser print; browser behavior untested. Estimates are not verified benefits. MFA is optional TOTP manual key enrollment; confirmation revokes sessions. No recovery or disable flow; loss of authenticator can lock out account. Secrets stored unencrypted in database: development only. Do not use real patient data.
Offline additive migration: stop app, back up database, run `python migrate.py` in backend with DATABASE_URL set. Version 8 marker is repeatable; existing startup create_all remains, no downgrade or historical migration chain. PostgreSQL not tested.
Tests: 10 passed, 1 deselected (legacy LangGraph missing); initial full run before migration test 9 passed, 1 failed. No live model, frontend or Docker verification.

## v0.9 Cloud
See docs/CLOUD-v9.md and docs/HIPAA-READINESS.md. Synthetic data only.

## v1.0.0-rc.1
See docs/RC1.md for limitations and test results. Synthetic data only.
