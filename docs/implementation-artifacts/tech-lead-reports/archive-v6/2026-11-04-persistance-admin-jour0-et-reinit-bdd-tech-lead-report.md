# 2026-11-04 — PostgreSQL 18 Persistence of Day-0 1st Administrator Account, `db:reset` Script & Anti-Silo Guardrails

- **Date**: 2026-11-04
- **Story / Sprint Key**: `2026-11-04-persistance-admin-jour0-et-reinit-bdd` (`Post-Epic 12 — Fix & Tech Lead Governance`)
- **Author / Context**: Resolution of the recurring reappearance of the initial Administrator account creation modal (`first-boot-admin-setup-modal`) on every open/refresh of the ORCIA URL (`http://127.0.0.1:3100`), end-to-end wiring (`apps/web` $\rightarrow$ `@orcia/api-client` $\rightarrow$ `apps/api` $\rightarrow$ `orcia_core.bootstrap` $\rightarrow$ PostgreSQL 18 `users`), creation of the Day-0 reset script (`infra/scripts/maintenance/09_reset_db_first_boot.py` / `pnpm db:reset`), and institutionalization in `GEMINI.md`, `CLAUDE.md`, and `TECH-LEAD-REPORT-TEMPLATE.md` of the mandatory pre-modification Tech Lead Report (`{YYYY-MM-DD}-{descriptif-court}-tech-lead-report.md`) and the 4 anti-silo guardrails (`Story 9.2`, `Story 12.1`, `Story 12.4`).
- **Associated Commits**: `working-tree`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Observed Symptom**: On every open or refresh (`F5`) of the ORCIA URL (`http://127.0.0.1:3100`), the blocking initial Administrator creation modal (`first-boot-admin-setup-modal`) reappeared systematically, even after creating the first account.
- **Root-Cause Diagnosis (3 disconnected silos across Stories `9.2`, `12.1`, and `12.4`)**:
  1. **Frontend Silo (`apps/web/src/components/platformSetupStore.tsx`, Story 12.4)**: The `PlatformSetupProvider` store held `platformAdmin` solely in an in-memory React `useState<ConfiguredPlatformAdmin | null>(null)` without calling the backend API or hydrating its state at startup.
  2. **Backend API Silo (`apps/api/src/orcia_api/routers/bootstrap.py`, Story 9.2)**: The `POST /api/v1/bootstrap/welcome-setup/first-admin` route only called `ProgressiveDay0AccostageService.initialize_first_platform_admin()` in Python RAM and never invoked the SQL adapter `create_first_platform_admin_on_postgres18()`.
  3. **Database & Vite Proxy Silo**: Script `04_backfill_system_bootstrap.py` inserted 3 fictional users (`karim.admin@orcia.io`, `marc.lead@orcia.io`, `nadia.dev@orcia.io`), no `db:reset` script allowed returning to Day-0 state (`COUNT(*) FROM users == 0`), and `apps/web/vite.config.ts` targeted port `8100` by default instead of FastAPI port `8000`.
- **Additional Methodological Requirement**: For any request requiring adjustments to ORCIA (outside or within a User Story), a Tech Lead report based on `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md` and named `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-{descriptif-court}-tech-lead-report.md` must be generated **before** making any code changes, and the 4 vertical wiring guardrails must be recorded in `GEMINI.md` and `CLAUDE.md`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `gitnexus_impact({target: "create_first_platform_admin_on_postgres18", direction: "upstream", repo: "ORCIA"})`: `impactedCount: 0` outside tests — confirming that the SQL adapter delivered in Story 9.2 was orphaned in `apps/api`.
  - `gitnexus_impact({target: "ProgressiveDay0AccostageService", direction: "upstream", repo: "ORCIA"})`: called by `apps/api/src/orcia_api/dependencies/__init__.py` and `apps/api/src/orcia_api/routers/bootstrap.py` (`risk: LOW`).
- **Exploration & Key Figures (Database / Containers / Benchmark)**:
  - Inspection of PostgreSQL 18 table `users` on `localhost:5433/orcia`: `3` users present from seed `04_backfill_system_bootstrap.py`.
  - After running `09_reset_db_first_boot.py --apply`: `cleared_tables=45`, `deleted_rows=59`, `remaining_users=0`, system catalog `bootstrap_artifacts` (`5` artifacts `orcia://system/bootstrap/*`) and `agent_definitions` (`1` DAG `assistant-agent`) fully preserved.
- **Refactoring Opportunities & Early Technical Debt Resolution**:
  - Reused `AuthAndOrgService.hasher.hash_password` (Argon2id) in `routers/bootstrap.py` to hash the 1st administrator's password prior to SQL persistence.
  - Cleanly exposed `create_first_platform_admin_on_postgres18` and `get_first_platform_admin_from_postgres18` in the `orcia_core.bootstrap` public API to comply with `AD-19` (`lint-imports`: forbids importing `_internal` from `orcia_api`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No additional Alembic migration required: the `users` table (`id UUID PRIMARY KEY`, `email`, `display_name`, `password_hash`, `is_platform_admin`, `human_profile`, `preferred_locale`) already exists.
- Created operational maintenance script [`infra/scripts/maintenance/09_reset_db_first_boot.py`](file:///home/romain/Documents/Projects/ORCIA/infra/scripts/maintenance/09_reset_db_first_boot.py):
  - Respects *Append-Only* triggers on `audit_ledger` and `blackboard_snapshots` by using `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` (since PostgreSQL triggers are `BEFORE UPDATE OR DELETE`, `TRUNCATE` is allowed without disabling triggers).
  - Idempotently re-seeds the system foundation (`orcia://system/bootstrap/*` and `assistant-agent`) with `0` rows in `users`.
  - `--dry-run` mode by default (rollback) and `--apply` to commit, exposed via `scripts/manage.py reset-db` and `pnpm db:reset`.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- [`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_first_user_guard.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_first_user_guard.py):
  - Added `get_first_platform_admin_from_postgres18(engine)` returning the 1st administrator persisted in `users` (or `None` if `users` is empty).
- [`packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py):
  - Removed hardcoded `self._completed_keys = {"first-admin"}` initialization in favor of an empty `set()` on Day 0.
  - Enriched `AccostageStatusReport` with `first_admin_initialized: bool`, `first_admin_email: str | None`, and `first_admin_display_name: str | None`, and added `sync_first_admin_from_record()`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- [`apps/api/src/orcia_api/routers/bootstrap.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/bootstrap.py) & [`apps/api/src/orcia_api/schemas/bootstrap.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/schemas/bootstrap.py):
  - `GET /api/v1/bootstrap/accostage-status` queries PostgreSQL 18 via `get_first_platform_admin_from_postgres18(engine)` when `session_maker` is available, synchronizes `ProgressiveDay0AccostageService`, and returns `first_admin_initialized`, `first_admin_email`, and `first_admin_display_name`.
  - `POST /api/v1/bootstrap/welcome-setup/first-admin` hashes the password via Argon2id and executes `create_first_platform_admin_on_postgres18(engine, ...)` under `LOCK TABLE users IN EXCLUSIVE MODE` (returning `HTTP 409 ERR_FIRST_ADMIN_ALREADY_INITIALIZED` in RFC 9457 if an account already exists).
- [`packages/api-client/src/domains/bootstrapAndOntology.ts`](file:///home/romain/Documents/Projects/ORCIA/packages/api-client/src/domains/bootstrapAndOntology.ts):
  - Regenerated the OpenAPI 3.1 schema (`scripts/export_openapi.py`) and added typed methods `getAccostageStatus()`, `createWelcomeSetupFirstAdmin()`, and `registerProgressiveLlmEndpoint()`.

### 2.4 User Interface & Experience (`apps/web/`)
- [`apps/web/src/components/platformSetupStore.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/platformSetupStore.tsx) & [`apps/web/src/components/ShellContainer.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/ShellContainer.tsx):
  - Immediate local persistence in `localStorage` (`orcia.platform_admin.v1`) paired with hydration/reconciliation on mount via `getAccostageStatus()` against PostgreSQL 18:
    - If the database already contains the Admin account (`first_admin_initialized: true`), `platformAdmin` is hydrated and `first-boot-admin-setup-modal` is no longer shown.
    - If the database was reset (`first_admin_initialized: false`), the local cache is automatically purged and the modal reappears.
  - When submitting the form in `ShellContainer.tsx`, calls `createWelcomeSetupFirstAdmin()` to record the account in PostgreSQL 18 before closing the modal.
- [`apps/web/vite.config.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/vite.config.ts):
  - Aligned the default `/api` proxy port to `8000`.

### 2.5 Documentation Governance (`GEMINI.md`, `CLAUDE.md`, `TECH-LEAD-REPORT-TEMPLATE.md`)
- Added to [`GEMINI.md`](file:///home/romain/Documents/Projects/ORCIA/GEMINI.md) and [`CLAUDE.md`](file:///home/romain/Documents/Projects/ORCIA/CLAUDE.md) the mandatory rule:
  - **Before any modification to the ORCIA project** (whether a User Story `{story-key}` or an ad-hoc adjustment/fix request), generate a Tech Lead Report in `docs/implementation-artifacts/tech-lead-reports/` based on `TECH-LEAD-REPORT-TEMPLATE.md` and prefixed with today's date plus a short descriptor (`{YYYY-MM-DD}-{descriptif-court}-tech-lead-report.md` for any out-of-Story request, or `{story-key}-tech-lead-report.md` for a sprint Story).
  - Added the **4 anti-silo guardrails**: (1) Zero orphan SQL adapters (`gitnexus_impact`), (2) Vertical integration test `HTTP ➔ PostgreSQL 18`, (3) Prohibition of ephemeral `useState` domain stores and `F5` survival test (`unmount()` + `render()`), (4) Validation on a clean Day-0 database via `pnpm db:reset`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Created / Modified / Refactored) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_first_user_guard.py` | Modified | Added `get_first_platform_admin_from_postgres18` to read back the 1st admin from PostgreSQL 18 |
| `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py` | Modified | Clean Day-0 default state and enriched `AccostageStatusReport` |
| `packages/orcia-core/src/orcia_core/bootstrap/__init__.py` | Modified | Public re-export of Day-0 SQL guards (`AD-19`) |
| `apps/api/src/orcia_api/schemas/bootstrap.py` | Modified | Added `first_admin_initialized`, `first_admin_email`, `first_admin_display_name` to `AccostageStatusResponse` |
| `apps/api/src/orcia_api/routers/bootstrap.py` | Modified | Wired `GET /accostage-status` and `POST /welcome-setup/first-admin` to PostgreSQL 18 + Argon2id |
| `packages/api-client/src/domains/bootstrapAndOntology.ts` | Modified | Added `getAccostageStatus`, `createWelcomeSetupFirstAdmin`, and `registerProgressiveLlmEndpoint` |
| `apps/web/src/components/platformSetupStore.tsx` | Modified | Hydration from `GET /api/v1/bootstrap/accostage-status` + `localStorage` synchronization |
| `apps/web/src/components/ShellContainer.tsx` | Modified | Persistence via `POST /api/v1/bootstrap/welcome-setup/first-admin` upon creating the 1st Admin |
| `apps/web/vite.config.ts` | Modified | Aligned default API proxy port to `8000` |
| `infra/scripts/maintenance/09_reset_db_first_boot.py` | Created | Day-0 reset script (`--dry-run` / `--apply`) preserving *Append-Only* triggers |
| `scripts/manage.py` & `package.json` | Modified | Added `reset-db` command and `pnpm db:reset` script |
| `tests/integration/test_story_9_2_first_user_lock_postgres18.py` | Modified | Added HTTP FastAPI $\rightarrow$ PostgreSQL 18 integration test + test for `09_reset_db_first_boot.py` |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modified | Added reload survival test (`unmount()` then `render()`) after admin creation |
| `GEMINI.md`, `CLAUDE.md` & `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md` | Modified | Recorded date-prefixed Tech Lead Report requirement (`YYYY-MM-DD-descriptif-court`) and the 4 anti-silo guardrails |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**: `19 passed` in unit tests on the Bootstrap/Day-0 suite, `5 passed` in `testcontainers` PostgreSQL 18 integration, `19 passed` under Vitest (`apps/web`).
- **Measured performance**: `GET /api/v1/bootstrap/accostage-status` `< 5 ms`, full Day-0 reset (`09_reset_db_first_boot.py --apply`) `< 120 ms` (`45` tables purged).
- **Static quality & Architecture**:
  - `ruff check` & `ruff format --check`: `0 warning`
  - `mypy --strict` & `pnpm typecheck`: `0 error`
  - `lint-imports`: `5 contracts kept, 0 broken`
  - `lint_spine.py`: `ok: true, 0 findings`
  - `gitnexus_detect_changes()`: Scope verified and compliant (`create_first_platform_admin_on_postgres18` and `get_first_platform_admin_from_postgres18` now wired to `routers/bootstrap.py`).

### 3.3 Validation & Testing Procedure (5 `AD-17` Layers)
- **Layer 1 — Unit Tests (`pytest`, `Vitest`)**: Validation of `ProgressiveDay0AccostageService` (`first_admin_initialized: False` initially then `True` after creation) and React unmount/remount survival in `apps/web/src/__tests__/i18n-and-shell.test.tsx`.
- **Layer 2 — Integration Tests (`testcontainers-python` PostgreSQL 18)**: End-to-end validation in `tests/integration/test_story_9_2_first_user_lock_postgres18.py` (`GET /accostage-status` $\rightarrow$ `POST /welcome-setup/first-admin` $\rightarrow$ `SELECT` check in `users` $\rightarrow$ `GET /accostage-status` $\rightarrow$ `409` rejection of second call $\rightarrow$ reset via `09_reset_db_first_boot.py`).
- **Layer 3 — API Contract Tests (`openapi-typescript` 0-diff)**: OpenAPI 3.1 schemas regenerated (`docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/openapi/domains/bootstrap.openapi.json`).
- **Layer 4 — AI Orchestration Tests**: No impact on LLM cassettes (`DeterministicCassetteLLM`).
- **Layer 5 — E2E Verification on Active Local Services**: Local database reset (`0` users) and API `:8000` + Web `:3100` operational.
