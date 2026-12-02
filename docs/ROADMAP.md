# DentalPilot development roadmap

## RC.2 baseline

The last delivered version is v1.0.0-rc.2 per the master instructions. For RC.3, the verified Git baseline is remote main at `eecf6a4f18ef2a4984c3eaa6c1ae00f06cc3514c`. The Git remote advertised main, `codex/repair-research-and-dependencies`, and `codex/staff-account-management`, with no tags. The GitHub releases page showed no published releases. The pull request list showed one open PR, #2.

PR #2 head `628968d` adds the owner staff roster, revocation UI, legacy audit-based revocation status, login row locking, and session revocation tests. It targets `codex/repair-research-and-dependencies` at `d78652f`. Current main adds MFA and recovery paths that overlap with the login and revocation changes. Integrate against current main and verify existing MFA, one-time recovery, tenant filters, and concurrent login versus revocation. Review account owners and other tenants as explicit negative cases.

## RC.3 acceptance criteria

| Area | Required evidence |
| --- | --- |
| Build and dependencies | Clean Python and Node installs, backend pytest, frontend production build and browser smoke, and a CI conflict-marker check. Record dependency audit findings and their disposition. |
| PostgreSQL | Demonstrate that the application database role cannot bypass RLS. Verify cross-tenant reads and writes and same-revision workspace saves. Exercise migrations from an empty database and an RC.2 fixture. Verify migration and runtime roles with distinct credentials and grants. |
| Accounts and billing | Verify owner and staff authorization, MFA, recovery, and revocation against the current app. Exercise Stripe sandbox signature validation, replay handling, and entitlement changes. |
| User workflows | Exercise sign-in, patient workflows and treatment planning with synthetic fixtures in Playwright. Check keyboard navigation and responsive layouts. |
| Operations | Record a restore drill and private synthetic-data staging smoke. Keep live AI research opt-in and record its evaluation protocol separately from product tests. |
| Review | Attach actual test results and contributor evidence to a feature-branch PR. Human approval is required for merge. |

## Delivery order

1. Restore reproducible installs and automated tests. Start with the dependency manifest and add CI coverage for conflict markers and real PostgreSQL behavior.
2. Complete versioned migrations, split runtime and migration roles, then integrate staff account improvements without regressing MFA or recovery.
3. Verify Stripe sandbox behavior and expand browser, accessibility, dependency and security checks.
4. Rehearse recovery and private staging with synthetic data. Prepare clinical AI evaluation protocols and record independent AI reviews when available.
5. Scope DentalPilot Connect once the practice-management and release gates are stable.

## RC.3 changes in progress

- Resolved the backend requirements conflict while retaining LangGraph 1.2.24 and the added cryptography, Redis, Stripe and Alembic requirements.
- Added CI coverage for conflict markers and a PostgreSQL 16 job covering tenant isolation and concurrent workspace writes.
