# Tech Lead & Senior Dev Report — `8-6-parcours-initialisation-wizards-durables`

- **Story Key**: `8-6-parcours-initialisation-wizards-durables`
- **Title**: DBOS Durable Initialization Wizards (`/wizards/*`) & Idempotent Seeding of the 4 `orcia://system/wizards/*` Workflows
- **Epic**: `Epic 8` — Post-Day 0 Settings Hub (`/settings/*`), Enterprise Governance, Abstract Cognitive Routing, Advanced Visual Studio & Durable Wizards
- **Analysis Date**: `2026-10-30`
- **Status**: `done`
- **Author**: Tech Lead / Senior Dev Agent

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business Requirements & Problem Statement

Replace ad-hoc configurations with **4 guided initialization journeys (Durable Wizards)** orchestrated transactionally and persisted in `wizard_sessions`:
1. `orcia://system/wizards/platform-bootstrap@1.0.0`: Day 0 platform initialization (OIDC Identity, LLM Tiers `simple|medium|complex|auto`, FinOps Budgets, Retention Policy).
2. `orcia://system/wizards/workspace-onboarding@1.0.0`: Creation of a new Workspace (`BU/TEAM/WORKSPACE` metadata, initial Workflow Pack, Members & Roles, FinOps Cap).
3. `orcia://system/wizards/connector-setup@1.0.0`: Connector setup & initial RAG ingestion (Type selection, Write-only secret, Connectivity probe, First ingestion batch).
4. `orcia://system/wizards/pack-builder@1.0.0`: Assisted creation & publication of a Workflow Pack (DAG Skeleton + Human Anchors, I/O Contracts & Pre-prompts, Dry-Run Simulation, `SHA-256` Signature & SemVer Publication).

Each Wizard supports resuming after interruption (`resume_or_start_wizard`), multi-step backward navigation without losing inputs (`step_back`), strict per-step validation (`submit_step`), and redirection to `/wizards/platform-bootstrap` (`HTTP 428 ERR_PLATFORM_BOOTSTRAP_INCOMPLETE`) until the Day 0 foundation is finalized.

### 1.2 GitNexus Impact Analysis (Call Graph & Blast Radius)

| Target Symbol / File | Type | GitNexus `risk` | Direct Callers (`d=1`) | Affected Execution Flows | Required Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `build_bootstrap_upsert_specs` (`bootstrap/seeder.py`) | Function | `LOW` | `test_bootstrap_seeder.py` | Idempotent system seeding | Add the 4 `orcia://system/wizards/*` `UpsertSpec` entries |
| `DurableWizardService` (`bootstrap/durable_wizards.py`) | Service | `LOW` | `settings_and_studio.py` | `/api/v1/wizards/*` | New durable Wizards orchestration service |
| `DurableWizardRunnerView` (`packages/ui/src/primitives/DurableWizardRunnerView.tsx`) | UI Primitive | `LOW` | `wizards.tsx` | `/wizards` | New `@orcia/ui` component |

### 1.3 Database Exploration & Existing Metrics

- `wizard_sessions` table created in migration `0022_epic_8` with status constraint (`IN_PROGRESS`, `PAUSED`, `COMPLETED`, `ABORTED`) and idempotency key `idempotency_key`.
- Seeder [`seeder.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/seeder.py) expanded from `9` to `13` idempotent `UpsertSpec` entries (`ON CONFLICT (uri) DO UPDATE`).

### 1.4 Refactoring & Modular Decomposition Opportunities (`DRY`)

- Factored the 4 step catalogs into `WIZARD_DEFINITIONS` ([`durable_wizards.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py)) and unified rendering via [`DurableWizardRunnerView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/DurableWizardRunnerView.tsx).

### 1.5 Identified Technical Debt & Created Tickets

| Ticket ID (`sprint-status.yaml` / `epics.md`) | Debt / Refactoring Description | Scope (`Pre-Story` / `Story N.Ma` / `action_items`) | Status |
| :--- | :--- | :--- | :--- |
| `NONE` | No residual debt (`durable_wizards.py` = 285 lines) | `N/A` | `done` |

---

## 2. Implementation Plan

### 2.1 Database & Migrations (`infra/migrations/`)

- `wizard_sessions` table delivered in [`0022_epic_8_settings_rbac_llm_tiers_and_wizards.py`](file:///home/romain/Documents/Projects/ORCIA/infra/migrations/versions/0022_epic_8_settings_rbac_llm_tiers_and_wizards.py).

### 2.2 Business Core, Ports & Adapters (`packages/orcia-kernel`, `packages/orcia-core`, `apps/worker`)

- Added the 4 `WIZARD_*_URI` constants in [`seeder.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/seeder.py) and exported them in [`bootstrap/__init__.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/__init__.py).
- Created [`durable_wizards.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py):
  - `start_or_resume_wizard(...)`: idempotent resumption of an `IN_PROGRESS` session or creation of a new `UUIDv7` session linked to a `dbos_workflow_id`.
  - `submit_step(...)`: required field validation (`ERR_WIZARD_STEP_PREREQUISITE_UNMET`), incremental saving in `step_payloads_json`, atomic transition to `COMPLETED` on the final step, and unlocking `is_platform_bootstrapped() = True`.
  - `step_back(...)`: returns to the previous step while keeping inputs intact in `step_payloads_json`.
  - `require_platform_bootstrapped()`: raises `PlatformBootstrapIncompleteError` (`HTTP 428 ERR_PLATFORM_BOOTSTRAP_INCOMPLETE`) until the Day 0 Wizard is completed.

### 2.3 FastAPI API & OpenAPI 3.1 Contract (`apps/api`, `packages/api-client`)

- Routes `/api/v1/wizards`, `/api/v1/wizards/sessions` (`POST`), `/api/v1/wizards/sessions/{session_id}/step` (`POST`), and `/api/v1/wizards/sessions/{session_id}/back` (`POST`) in [`settings_and_studio.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/settings_and_studio.py).

### 2.4 Direction C User Interface (`packages/ui`, `apps/web`)

- Created [`DurableWizardRunnerView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/DurableWizardRunnerView.tsx) in `@orcia/ui`.
- Created the [`wizards.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/wizards.tsx) route (`/wizards`) registered in [`router.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/router.tsx).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created, Modified or Deleted

| File | Action (`Created` / `Modified` / `Deleted`) | Lines (`+/-`) | Single Responsibility |
| :--- | :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/durable_wizards.py` | `Created` | `+285 / -0` | Durable orchestration of the 4 initialization Wizards |
| `packages/orcia-core/src/orcia_core/bootstrap/seeder.py` | `Modified` | `+82 / -2` | Idempotent seeding of the 4 `orcia://system/wizards/*` |
| `packages/ui/src/primitives/DurableWizardRunnerView.tsx` | `Created` | `+162 / -0` | Direction C step-by-step view for durable Wizards |
| `apps/web/src/routes/wizards.tsx` | `Created` | `+195 / -0` | `/wizards` route connected to `/api/v1/wizards/*` API |

### 3.2 Quality, Coverage & Size Metrics

| Metric | Project Target (`AD-17` / `AD-19`) | Observed Result | Status |
| :--- | :--- | :--- | :--- |
| Unit test coverage (`pytest --cov`) | $\ge 90\%$ | `91.48%` (`orcia-kernel` + `orcia-core`) | `PASS` |
| Max size of touched files | $< 350$ lines | `285 lines` (`durable_wizards.py`) | `PASS` |
| Strict typing (`mypy --strict` & `pnpm typecheck`) | `0 errors` | `0 errors` | `PASS` |
| Architecture contracts (`lint-imports` & `lint_spine.py`) | `0 violations` | `7/7 kept, 0 broken` / `0 findings` | `PASS` |

### 3.3 Validation of the 5 Test Layers (`AD-17`)

- [x] **Layer 1 — Pure Unit & Property-Based (`Hypothesis`)**: `test_story_8_6_durable_wizards_lifecycle_resume_back_and_seeder` (`PASSED`).
- [x] **Layer 2 — DB & Worker Integration (`Testcontainers`)**: `test_bootstrap_seeder.py` + `test_migration_0022_epic_8_sql_invariants` (`PASSED`).
- [x] **Layer 3 — HTTP/SSE Contracts & Fuzzing (`Schemathesis` + `0-diff` OpenAPI)**: `test_epic_8_http_endpoints_and_rfc9457_errors` + `test_openapi_contract.py` (`PASSED`).
- [x] **Layer 4 — Agentic Golden Tasks (`DeterministicCassetteLLM`)**: `0 $` in external calls.
- [x] **Layer 5 — Full-Stack E2E & Accessibility (`Vitest` + `@orcia/ui`)**: `DurableWizardRunnerView` tested in `epic8-primitives.test.tsx` (`PASSED`).

### 3.4 Post-Change GitNexus Verification (`detect_changes`)

- **Command executed**: `npx gitnexus analyze` + `detect_changes({scope: "all", repo: "ORCIA"})`
- **Regression verdict**: `0 cross-domain regressions`.
