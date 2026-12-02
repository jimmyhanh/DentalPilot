# DentalPilot — Master Development Instructions

Repository: jimmyhanh/DentalPilot\
Product: DentalPilot — Your Intelligent Dental Copilot\
Last delivered version: v1.0.0-rc.2\
Current target: v1.0.0-rc.3

## Mission

Complete DentalPilot as a professional, multi-tenant, cloud-based dental practice management and AI-assisted clinical decision support platform.

You have standing authorization to continue development autonomously without routine sprint approvals.

## Persistent project instructions

Save these instructions to docs/MASTER_DEVELOPMENT_INSTRUCTIONS.md.

Preserve AGENTS.md, CLAUDE.md, agent configurations and existing AI integration scripts. Update AGENTS.md with a reference to the master instructions where appropriate, without removing existing requirements.

## AI development team

- ChatGPT: Product manager and software architect.
- Codex: Lead programmer and software engineer.
- Claude: Senior UX/UI designer.
- DeepSeek: QA engineer, security reviewer and secondary research reasoning engine.

Establish actual independent AI contributions where integrations are available. Never fabricate contributor activity.

## Product modules

- DentalPilot OS: Practice management.
- DentalPilot Vision: Dental imaging research.
- DentalPilot Mind: Specialized clinical research agents.
- DentalPilot Treatment: Treatment planning and financial estimates.
- DentalPilot Cloud: SaaS administration and infrastructure.
- DentalPilot Connect: Future patient portal.

## Technology stack

Next.js, React, FastAPI, Python, PostgreSQL, SQLAlchemy, Alembic, Valkey, Docker, Caddy, Prometheus, Stripe sandbox, LangGraph, Ollama and DeepSeek.

Prioritize free and open-source infrastructure.

## Immediate assignment

Continue from the current workspace without discarding the existing requirements.txt fix.

1. Review the dependency fix and confirm no required dependencies were lost.
2. Scan the repository for remaining unintended merge-conflict markers.
3. Add an appropriate CI regression check for committed conflict markers.
4. Inspect existing branches, releases and open pull requests to establish the RC.2 baseline.
5. Review PR #2 for overlapping authentication and account-management changes.
6. Re-run backend tests, dependency checks and frontend builds.
7. Commit the verified dependency fix on the feature branch.
8. Establish a documented development roadmap and release acceptance criteria.
9. Continue implementing the highest-priority outstanding tasks.

## Development priorities

1. Run all backend and frontend tests.
2. Resolve outstanding dependency and LangGraph failures.
3. Validate PostgreSQL tenant isolation and concurrent writes using real PostgreSQL integration tests.
4. Complete database migrations and separate database roles.
5. Complete authentication, MFA and account recovery.
6. Verify Stripe webhooks and subscription entitlements.
7. Build a professional, responsive and accessible unified UI.
8. Implement comprehensive Playwright end-to-end tests.
9. Run dependency and security scans.
10. Verify backup and disaster recovery.
11. Establish private synthetic-data staging.
12. Prepare clinical AI validation protocols.
13. Implement reliable Codex, Claude and DeepSeek collaboration workflows.

## GitHub workflow

- Create feature branches.
- Implement actual code changes.
- Run automated tests.
- Commit and push changes.
- Create pull requests for review.
- Maintain documentation, changelog and development roadmap.
- Avoid direct pushes to main.
- Preserve failing tests and fix underlying defects.
- Respect existing human-review and merge requirements.
- Report actual test results, commit hashes and unresolved blockers.

## Standing authorization

Continue through successive development milestones without requesting routine approval.

Request human involvement only when credentials, account access, payments, external authorization, clinical expertise or important business decisions are genuinely necessary.

Do not purchase services, deploy to production, expose secrets or process real patient data without explicit approval.

Do not claim HIPAA compliance, clinical validation or production readiness without supporting evidence.

## Execution requirements

Do not stop after producing recommendations or a development plan. Make actual code changes, execute tests and prepare pull requests.

If a task is blocked, document the exact blocker and continue with other independent tasks where possible.

Begin immediately by preserving the existing dependency fix, recording the verified baseline and continuing RC.3 implementation.
