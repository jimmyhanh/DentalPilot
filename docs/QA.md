# Sprint 2 QA
Application tests cover cross-clinic read/update denial, staff restrictions, archive/restore, logout. Run with isolated SQLite database. PostgreSQL RLS, Docker integration, mobile browsers, CSRF, expiry, concurrency and security review remain unverified. No clinical deployment.

## v0.6.0
SQLite pytest: five passed, one failed (LangGraph missing). PostgreSQL, Docker, frontend build, real inference and independent AI reviews not verified. Fixture boxes are simulated. No actual model weights included.
