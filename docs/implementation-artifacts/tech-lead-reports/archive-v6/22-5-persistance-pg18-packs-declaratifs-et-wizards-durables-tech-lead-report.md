# Story 22.5 — PG18 Persistence for Declarative Packs (`declarative_pack_bundles`) & Durable Wizard Journeys (`wizard_sessions`)

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `22-5-persistance-pg18-packs-declaratifs-et-wizards-durables` (`Epic 22` — Wave 1)
- **Capability(ies)**: `CAP-055`, `CAP-056`, `CAP-057`, `CAP-150` (`failed_e2e` anchors on `22-5`) — classification: `feature`
- **Author / Context**: `bmad-architect-worker` (Story 21.9 pre-implementation initialization) — Resolves remediation streams **`REM-14`** and **`REM-15`** (`synthese-remediation-sally-winston-epic-21.md`). Covers `FR-11`, `FR-13`, `FR-14`, `FR-28`, `FR-31`, `FR-34`, `FR-35`, `AD-1`, `AD-2`, `AD-16`, `AD-20`, `NFR-REL-1`, `UJ-19`.
- **Associated Commits**: `Pending implementation (initialized on 575cf4a)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **RAM Silo `declarative_pack_bundles` (`REM-14`, `2` failures)**:
  - `routers/packs.py:38-43` and `core_and_lifespan.py:291-294` load YAML manifests from `packs/<domain>/` into the in-memory list `app.state.declarative_pack_bundles` **without ever synchronizing or writing to PostgreSQL 18**. During test `18-catalog` #3, the `declarative_pack_bundles` table has `0` rows.
- **Double RAM silo on `/wizards` & ergonomics defects (`REM-15`, `2` failures)**:
  - On the frontend, `apps/web/src/routes/wizards.tsx:52-103` (`WizardsRouteComponent`) stores `currentStep` and `status` in pure React `useState` without ever calling `@orcia/api-client` (`GET`/`POST` `/api/v1/wizards`). On `F5` refresh, state is lost and `wizard-completed-badge` does not appear.
  - On the backend, `core_and_lifespan.py:291-294` instantiates `DurableOnboardingWizardService()` without an `AsyncEngine`, leaving `wizard_sessions` empty in PG18.
  - Visually (Sally's finding on `18-catalog` #4), the `/wizards` screen displays the raw identifier `sdlc_tech_lead · Étape 1/5`, redundant triple numbering `1. #1/5 1. Organisation & Équipe`, and pushes the active step form below the fold.
- **Associated E2E failures & archived PNG screenshots (`4` E2E failures)**:
  - `18-catalog-packs-wizards-and-mcp-bench.spec.ts` #3 (`declarative_pack_bundles`, Desktop + Mobile ×2): [Desktop Packs](../e2e-campaign-epic-21/screenshots/18-catalog-packs-wizards-and-mcp-bench/desktop-cockpit--registre-des-packs-declaratifs-et-export-zip-persistent-dans-declarative-pack-bundles-ap--failed.png) · [Mobile Packs](../e2e-campaign-epic-21/screenshots/18-catalog-packs-wizards-and-mcp-bench/mobile-companion--registre-des-packs-declaratifs-et-export-zip-persistent-dans-declarative-pack-bundles-ap--failed.png)
  - `18-catalog-packs-wizards-and-mcp-bench.spec.ts` #4 (`wizard_sessions` / `wizard-completed-badge`, Desktop + Mobile ×2): [Desktop Wizards](../e2e-campaign-epic-21/screenshots/18-catalog-packs-wizards-and-mcp-bench/desktop-cockpit--parcours-guide-d-initialisation-avec-retour-arriere-survit-a-f5-et-persiste-dans-wizard---failed.png) · [Mobile Wizards](../e2e-campaign-epic-21/screenshots/18-catalog-packs-wizards-and-mcp-bench/mobile-companion--parcours-guide-d-initialisation-avec-retour-arriere-survit-a-f5-et-persiste-dans-wizard---failed.png)

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `DurableOnboardingWizardService` (`packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py`): **`impactedCount: 1`** (`direct: 1` — `bootstrap/__init__.py`), risk **`LOW`**, `epistemic: exact`.
  - `load_declarative_pack_bundles` (`apps/api/src/orcia_api/routers/packs.py:38`): **`impactedCount: 12`** (`direct: 4` — `_workflows_helpers.py` & `packs.py`; `d=2: 8` — `workflows.py`), risk **`LOW`**, `epistemic: exact`.
  - `DurableWizardRunnerView` (`packages/ui/src/primitives/DurableWizardRunnerView.tsx`): **`impactedCount: 3`** (`direct: 1` — `WizardsRouteComponent` in `apps/web/src/routes/wizards.tsx`), risk **`LOW`**, `epistemic: exact`.
- **Affected PostgreSQL 18 Tables**: `declarative_pack_bundles` (`20261108_0910_declarative_packs_and_workflows_v2.py`), `wizard_sessions` (`0022`).
- **Refactoring & File Size Opportunities**:
  - Reuse the idempotent upsert pattern (`INSERT ... ON CONFLICT DO UPDATE`) from `bootstrap/seeder.py` to synchronize `packs/*/pack.yaml` into `declarative_pack_bundles` at FastAPI startup and on `GET /api/v1/packs` + `POST /api/v1/packs/export/{workspace_id}` (`packs.py`), while wiring `PacksRegistryPage.tsx` to `@orcia/api-client`.
  - Refactor actor resolution from JWT/PG18 (`_resolve_wizard_actor` with `rehydrate_bearer_subject_from_pg_if_missing`) and the hexagonal port `WizardSessionRepositoryPort` (no SQLAlchemy in `durable_wizards.py`, `AD-19`) + `WizardsStepForm.tsx` (`< 350` L on `routes/wizards.tsx`).
  - Refactor business labels for wizard profiles (`sdlc_tech_lead`, `ops_manager`, `secops_admin`) and `stepCounterConnector` in `apps/web/src/i18n/locales/admin_and_studio_labels.ts` (FR/EN).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- Both `declarative_pack_bundles` (`20261108_0910`) and `wizard_sessions` (`0022`) tables already exist. No destructive migration required; only verify the index/unique key (`pack_id` / `version`) enabling idempotent upsert of bundles and `session_id` / `wizard_key` on `wizard_sessions`.

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- **`declarative_pack_bundles` (`REM-14`)**:
  - Create `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_declarative_packs.py` (or inside `catalog/_internal/`) exposing `upsert_declarative_pack_bundles_sql(engine, bundles)` and `list_declarative_pack_bundles_sql(engine)` with `SHA-256` digest.
- **`DurableOnboardingWizardService` (`REM-15`)**:
  - Create `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_wizard_sessions.py` (`SqlWizardSessionRepository`) implementing `start_or_resume_wizard`, `get_session`, `save_step_and_advance` (with `step_back` preserving inputs and `COMPLETED` transition).
  - Inject this repository into `DurableOnboardingWizardService` without importing SQLAlchemy in `durable_wizards.py` (`AD-19`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`:
  - Idempotently synchronize manifests loaded from `packs/` into `declarative_pack_bundles` during lifespan (without `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`).
  - Instantiate `DurableOnboardingWizardService` with its SQLAlchemy Asyncio repository on PG18.
- `apps/api/src/orcia_api/routers/packs.py`: read/write `declarative_pack_bundles` during listing, publishing, and ZIP export (`GET`/`POST` `/api/v1/packs*`).
- `apps/api/src/orcia_api/routers/studio_and_wizards.py`: ensure `GET /api/v1/wizards`, `POST /api/v1/wizards/{type}/start`, `POST /api/v1/wizards/{id}/step` (forward/back) return PG18-persisted state with `403` observer check.
- Regenerate `@orcia/api-client` (`0-diff`) if response fields are adjusted.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `apps/web/src/routes/wizards.tsx`:
  - Remove the ephemeral progress `useState`; load initial state via `@orcia/api-client` (`GET /api/v1/wizards`) on mount and persist each forward/backward step via `POST` API, so `page.reload()` (`F5`) redisplays the exact current step or `wizard-completed-badge`.
- `DurableWizardRunnerView` (`packages/ui`):
  - Replace `sdlc_tech_lead` with its translated business label (`i18n`).
  - Remove redundant triple numbering `1. #1/5 1.` in favor of a single clean indicator (`Étape 1 sur 5`).
  - Move the active step and its form above the fold (compact `order`/layout).

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a / 1b**: unit tests on `DurableOnboardingWizardService` (non-lossy step back, completion), Vitest tests on `wizards.tsx` with `unmount()` + `render()` proving `F5` survival without local `useState`.
- **Layer 2 (`HTTP ➔ PG18`)**: pack bootstrap/export $\rightarrow$ `SELECT COUNT(*) FROM declarative_pack_bundles >= 1`; wizard journey `POST` + `step_back` + `complete` $\rightarrow$ `SELECT status, current_step FROM wizard_sessions`.
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`)**: validate `5 contracts kept, 0 broken`.
- **Security Layer**: `403 ERR_OBSERVER_MODE_READ_ONLY` rejection on `/api/v1/packs` and `/api/v1/wizards/*` mutations.
- **Layer 5 (Playwright E2E)**: targeted green status for `18-catalog` #3 and #4 (Desktop & Mobile, `F5` + PG18 `SELECT`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_declarative_packs.py` & `__init__.py` | Creation / Modification | Async PG18 SQL adapter `upsert_declarative_pack_bundles_sql`, `list_declarative_pack_bundles_sql` & `get_declarative_pack_bundle_sql` with `SHA-256` digest and JSONB manifest without cross-dependency on `orcia_core.packs`. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_wizard_sessions.py` | Creation | PG18 `SqlWizardSessionRepository` (`WizardSessionRepositoryPort`) for `start_or_resume_wizard_async`, `get_session_async`, `list_sessions_for_user_async`, `save_step_and_advance_async` & `update_session_state_async`. |
| `packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py` | Modification | Hexagonal port `WizardSessionRepositoryPort`, `*_async` methods, non-destructive `step_back` (retaining prior inputs), `COMPLETED` transition + `rag_reciprocity_verified`. |
| `packages/orcia-core/src/orcia_core/packs/loader.py` | Modification | Fixed `resolve_default_packs_root()` to target the monorepo `packs/` directory containing `*/pack.yaml` rather than the Python `orcia_core/packs` subpackage. |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` & `orchestration_and_settings.py` | Modification | Synchronized declarative packs in `declarative_pack_bundles` during lifespan (without `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`) and wired `DurableOnboardingWizardService` with `SqlWizardSessionRepository(db_engine)`. |
| `apps/api/src/orcia_api/routers/packs.py`, `studio_and_wizards.py` & `schemas/settings_and_studio.py` | Modification | PG18 synchronization on `GET /api/v1/packs` & `POST /api/v1/packs/export/{workspace_id}` via `is_pg_runtime_active`, new endpoints `GET /api/v1/wizards`, `GET /api/v1/wizards/sessions/{id}`, `POST /api/v1/wizards/sessions/{id}/step-back` with `enforce_not_observer_mode` (`403`). |
| `packages/api-client/openapi.json`, `src/generated/*`, `src/domains/{bootstrapAndOntology,workflowsV2}.ts`, `src/helpers.ts`, `src/index.ts` | Modification / Regeneration | Regenerated OpenAPI 3.1 SDK (`0-diff`) with `listDeclarativePacks`, `exportWorkspacePackZip` (`createRequestBinary`), `listWizardSessions`, `getWizardSession`, and `stepBackWizard`. |
| `packages/ui/src/primitives/DurableWizardRunnerView.tsx` | Modification | Display of translated business label (`profileLabels`), single indicator `Étape N sur 5`, `wizard-step-back-btn` button, and placement of the active panel above the fold. |
| `apps/web/src/i18n/locales/admin_and_studio_labels.ts`, `apps/web/src/features/settings/packs/PacksRegistryPage.tsx`, `apps/web/src/features/bootstrap/WizardsStepForm.tsx` & `apps/web/src/routes/wizards.tsx` | Creation / Modification | Wired `@orcia/api-client` on `/settings/packs` and `/wizards`, removed ephemeral progress `useState`, added RFC 9457 `[role="alert"]` error banners, and extracted `WizardsStepForm.tsx` (`< 350` L). |
| `tests/unit/test_declarative_packs_and_durable_wizards_persistence.py`, `tests/security/test_packs_and_wizards_observer_guard.py`, `tests/integration/test_declarative_packs_and_wizards_postgres18.py`, `apps/web/src/__tests__/{vitestPacksAndWizardsMockHandlers.ts,vitest.setup.ts,declarative-packs-and-durable-wizards-f5.test.tsx,epics-14-15-process-studio-v2-and-declarative-packs.test.tsx,i18n-and-shell.test.tsx}` | Creation / Modification | Full `AD-17` coverage (unit, `403 ERR_OBSERVER_MODE_READ_ONLY` security, `create_app()` integration without overrides on real PG18 + Redis, Vitest F5 `unmount()`/`render()`, and `openapi.json` handlers). |

### 3.2 Quantitative Results, Metrics & Quality
- **Story `22.5` combined test coverage (`unit + security + PG18 integration`)**: **`90.07 %`** (`569` statements, `39` missed, `136` branches, `29` partial — `--cov-fail-under=90` passed: `sql_declarative_packs.py` `95 %`, `packs/loader.py` `94 %`, `routers/packs.py` `91 %`, `routers/studio_and_wizards.py` `90 %`, `sql_wizard_sessions.py` `89 %`, `durable_wizards.py` `85 %`).
- **Python tests**: **`831 passed`** (`tests/unit`, `tests/security`, `tests/evals`), **`5 passed`** in `test_declarative_packs_and_durable_wizards_persistence.py` + `test_packs_and_wizards_observer_guard.py`, **`1 passed`** in `tests/integration/test_declarative_packs_and_wizards_postgres18.py` (`testcontainers` PG18 + Redis).
- **TypeScript / Vitest tests (`pnpm turbo run lint typecheck test`)**: **`9/9` green tasks** — `@orcia/ui` **`26/26` files (`110/110` tests)**, `@orcia/api-client` **`2/2` files (`13/13` tests)**, `@orcia/web` **`43/43` files (`171/171` tests)** including `declarative-packs-and-durable-wizards-f5.test.tsx` (`3/3`), `epics-14-15-process-studio-v2-and-declarative-packs.test.tsx` (`3/3`), `i18n-and-shell.test.tsx` (`26/26`), and `zero-dead-buttons-and-silent-catches-audit.test.tsx`.
- **Static quality & Architecture**:
  - `grep -rn "ORCIA_DISABLE_PG_BOOTSTRAP_SYNC" apps/api/src apps/worker/src packages/orcia-core/src packages/orcia-connectors/src`: **`0` occurrences**.
  - `.venv/bin/ruff check .` (`All checks passed!`) & `.venv/bin/ruff format --check .` (`1190 files already formatted`).
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker` (`Success: no issues found in 506 source files`).
  - `.venv/bin/lint-imports` (`Contracts: 5 kept, 0 broken`).
  - `.venv/bin/python scripts/export_openapi.py --check` (`0-diff`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py` (`0 findings`, `ok: true`).
  - `gitnexus_detect_changes({scope: "all", repo: "/home/romain/Documents/Projects/ORCIA"})`: `changed_count: 121`, `affected_count: 618`, `changed_files: 23`, `risk_level: "critical"`.

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a / 1b (Unit & Vitest UI)**:
  - `timeout --kill-after=5s 60s .venv/bin/pytest tests/unit/test_declarative_packs_and_durable_wizards_persistence.py tests/security/test_packs_and_wizards_observer_guard.py -v` (`5 passed`).
  - `pnpm --filter @orcia/web exec vitest run src/__tests__/declarative-packs-and-durable-wizards-f5.test.tsx` (`3 passed`) & `pnpm turbo run lint typecheck test` (`9/9` green tasks, `294/294` JS/TS tests).
- **Layer 2 (`HTTP ➔ PG18` on real Composition Root without overrides)**:
  - `timeout --kill-after=5s 180s .venv/bin/pytest tests/integration/test_declarative_packs_and_wizards_postgres18.py -v` (`1 passed in 22.86s` — `create_app()` via `app.router.lifespan_context(app)` without `dependency_overrides` or `app.state.*`, verified `SELECT COUNT(*) FROM declarative_pack_bundles >= 1` at boot and after `DELETE` + `GET /api/v1/packs` + `POST /api/v1/packs/export/{workspace_id}`, `/api/v1/wizards/sessions` -> `steps` -> `step-back` -> `COMPLETED` flow, `SELECT wizard_sessions`, and `app2` cold reload).
- **Layer 3 (Contracts & Architecture)**: `export_openapi.py --check` (`0-diff`), `lint-imports` (`5/5 kept`), `ruff`, `mypy --strict`, `lint_spine.py` (`0 findings`).
- **Security Layer & Layer 4 (Evals)**: `test_packs_and_wizards_observer_guard.py` (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` via `READ_ONLY_OBSERVER` header and `OBSERVER` JWT on all `5` packs/wizards mutations) and `tests/unit tests/security tests/evals` (`831 passed`).
- **Layer 5 (Playwright E2E)**: Consistency of `data-testid` selectors (`declarative-pack-card-sdlc`, `export-pack-sdlc-zip-btn`, `packs-registry-status-banner`, `exported-pack-zip-filename`, `wizard-step-form-1..5`, `wizard-step-back-btn`, `wizard-completed-badge`) verified in `apps/web/e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts` (#3 & #4; full execution in Wave 4 in `Story 22.9`).
