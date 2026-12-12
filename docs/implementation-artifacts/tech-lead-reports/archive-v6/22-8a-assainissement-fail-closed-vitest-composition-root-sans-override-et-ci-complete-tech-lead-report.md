# Story 22.8a — Fail-Closed Sanitization of `vitest.setup.ts` Validated Against OpenAPI, Override-Free Composition Root Audit / Zero RAM Silos & Complete 5-Layer GitHub Actions CI Pipeline

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: `2026-11-19`
- **Story / Sprint Key**: `22-8a-assainissement-fail-closed-vitest-composition-root-sans-override-et-ci-complete` (`Epic 22` — Wave 3 / Test Architecture & CI Closure)
- **Capability(ies)**: `CAP-100` (hygiene — structural eradication of Vitest, Layer 2, and CI false positives, without new `CAP-*` entry) — classification: `hygiene`
- **Author / Context**: Tech Lead (`Amelia`) & Architect (`Winston`) — Intercalary story derived from Epic 21 root-cause analysis (`RC-1`, `RC-2`, `RC-7`) (`2026-11-18-rca-epic-21-enrichissement-22-8-et-story-22-8a-tech-lead-report.md`). Scheduled after `Story 22.8` and before `Story 22.9` (`AD-1`, `AD-17`, `AD-19`, `NFR-TEST-1`).
- **Associated Commits**: `feat/epic-22-remediation-pg18-direction-c` (`Story 22.8a` commit)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Track 1 — `vitest.setup.ts` false positives (`2,951` lines, *Fail-Open* mode)**:
  - `apps/web/src/__tests__/vitest.setup.ts` replaces `globalThis.fetch` with `vitestFetchTransport` (`L2951`) backed by a permissive `backendState` that accepted `"ws-1"`, ignored Pydantic's strict `extra="forbid"` validation, and returned `return jsonResponse({})` (`L2948`) for any unhandled URL. This file far exceeds the `300–400` line threshold (`GEMINI.md`) and masked at Layer 1b the `404`/`422`/`403` errors later observed in E2E.
- **Track 2 — Layer 2 Composition Root bypass & RAM/SQL dual-mode**:
  - Several PostgreSQL 18 integration tests directly instantiate `Sql*Repository` without `create_app()`, and `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py:L138-L145` manually injected `app.state.dbos_uow = uow` with `dependency_overrides`, hiding that `core_and_lifespan.py` left `dbos_uow = None`.
  - Several service constructors in `packages/orcia-core` still tolerated an implicit `session_factory=None -> RAM dict` fallback, and the "Zero Orphan SQL Adapter" rule remained manual.
- **Track 3 — Partial GitHub Actions CI & fragmented coverage**:
  - The repository only contains `.github/workflows/e2e.yml` (launched late on `2026-11-08` and limited to `pnpm e2e`), without a workflow running `ruff`, `mypy --strict`, `lint-imports`, `lint_spine.py`, `export_openapi.py --check`, `pnpm turbo run lint typecheck test`, `pnpm site:check`, Python suites (`unit`, `integration`, `contract`, `evals`, `security`) with combined global coverage `--cov=packages/orcia-core --cov-fail-under=90`, or sharded Playwright (`--retries=0`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "ORCIA"`, `direction: "upstream"`)**:
  - `initialize_app_services` (`apps/api/src/orcia_api/dependencies/core_and_lifespan.py`): `impactedCount: 240`, risk **`CRITICAL`** (`direct: 25`, `d=2: 122`, `d=3: 93`, `processes_affected: 168`, `modules_affected: 9`).
  - `create_app` (`apps/api/src/orcia_api/main.py`): `impactedCount: 4`, risk **`LOW`** (`direct: 1`).
  - `StartReflexiveExecutionRequest` (`apps/api/src/orcia_api/schemas/reflexive_execution.py`): `impactedCount: 5`, risk **`LOW`** (`direct: 2`, `d=2: 1`, `d=3: 2`).
- **Refactoring & file size control (`< 350` L)**:
  - Split `apps/web/src/__tests__/vitest.setup.ts` (`2,951` L) into domain-specialized submodules under `apps/web/src/__tests__/setup/` (`< 350` L each) sharing a single validator against `packages/api-client/openapi.json`.
  - Remove all `session_factory=None` fallbacks in `packages/orcia-core` in favor of mandatory `RepositoryPort` interfaces (`tests/unit/fakes/` reserved for unit tests).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No new table required; full verification of the Alembic chain in the CI `python-integration-pg18` job.

### 2.2 Hexagonal Core, AST Audits & Composition Root (`packages/orcia-core/`, `tests/`)
- **Removal of RAM/SQL dual-mode in `packages/orcia-core`**: require an explicit adapter/port in persisted services (zero fallback RAM `dict` in production; fakes strictly under `tests/unit/fakes/`).
- **Override-free Composition Root integration test** (`tests/integration/test_composition_root_zero_ram_silo_postgres18.py`):
  - Boots `create_app()` against real PostgreSQL 18 + Redis containers **without any `app.dependency_overrides` or manual `app.state` assignment**.
  - Verifies that `app.state.db_engine`, `app.state.session_maker`, and `app.state.dbos_uow` are initialized and non-`None`, resolves every router `Depends(get_*_service)` dependency, and checks that no injected service holds RAM business storage without a SQL repository.
- **Layer 2 cleanup & AST audits**:
  - Remove manual `app.state.dbos_uow = uow` injection in `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py` and use the real Composition Root.
  - Create `tests/unit/test_integration_no_manual_app_state_audit.py` forbidding writes to `app.state.*` or `dependency_overrides` in vertical HTTP integration tests (outside `$0` LLM fakes).
  - Create `tests/unit/test_zero_orphan_sql_adapters_audit.py` verifying via AST that every `_internal/sql_*.py` module is wired in `apps/api/src/orcia_api/dependencies/` or `apps/worker/`, without `if uow is None: return None` fallbacks.

### 2.3 Backend API Layer, Contracts & *Fail-Closed* Vitest Transport (`apps/web/src/__tests__/`)
- **`< 350` L split and hardening of `vitest.setup.ts`**:
  - Split `apps/web/src/__tests__/vitest.setup.ts` (`2,951` L) into `< 350` L modules under `apps/web/src/__tests__/setup/` (`transportAndOpenApiValidator.ts`, `authAndOrgMockHandlers.ts`, `workspacesAndCatalogMockHandlers.ts`, `assistantAndProcessMockHandlers.ts`, etc.).
  - Remove `return jsonResponse({})` (`L2948`) to switch `vitestFetchTransport` to **Fail-Closed** mode (`throw new Error(...)` on any explicitly unhandled route).
  - Validate every request passing through `vitestFetchTransport` against `packages/api-client/openapi.json`: path/method existence, strict UUID compliance for every `format: "uuid"` parameter (blocking `"ws-1"` in `< 1 s`), and `required` / `additionalProperties: false` validation on the JSON payload.
  - Create `apps/web/src/__tests__/vitest-transport-fail-closed-openapi.test.ts` proving immediate rejection of an unknown route, an invalid UUID (`"ws-1"`), and an undeclared field.

### 2.4 Complete 5-Layer GitHub Actions CI Pipeline (`.github/workflows/`)
- Create `.github/workflows/ci.yml` and align `.github/workflows/e2e.yml` around 4 blocking jobs:
  1. `static-and-contracts` (`< 2 min`): `ruff check .`, `ruff format --check .`, `mypy --strict`, `lint-imports`, `lint_spine.py`, `export_openapi.py --check`, `check_implementation_docs.py`, `pnpm turbo run lint typecheck test`, `pnpm site:check`.
  2. `python-unit-evals-security`: `pytest tests/unit tests/contract tests/conformance tests/evals tests/security --cov=packages/orcia-core --cov-report=xml`.
  3. `python-integration-pg18`: `pytest tests/integration --cov=packages/orcia-core --cov-append --cov-report=xml` then `coverage combine` + `coverage report --fail-under=90` across **all of `packages/orcia-core`** (including `sql_*.py`).
  4. `playwright-e2e-sharded`: sharded execution (`matrix.shard: [1/4 .. 4/4]`, `--retries=0 --max-failures=0 --timeout=35000`), JSON result merge, and final verification via `pnpm site:check` + PNG capture archiving as CI artifact.

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a (`pytest`)**: `test_integration_no_manual_app_state_audit.py`, `test_zero_orphan_sql_adapters_audit.py` + combined global threshold `>= 90 %`.
- **Layer 1b (`Vitest`)**: `vitest-transport-fail-closed-openapi.test.ts` and green status across all of `@orcia/web` (`39+` files) under OpenAPI-validated *Fail-Closed* transport.
- **Layer 2 (`testcontainers` PG18 + Redis)**: `test_composition_root_zero_ram_silo_postgres18.py` without overrides or workarounds.
- **Layer 3 & CI Governance**: syntax/structural validation of `.github/workflows/{ci,e2e}.yml` workflows and `pnpm site:check`.
- **Layer 5 (Playwright E2E)**: preparation of `--retries=0` sharded execution before `Story 22.9`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/vitest.setup.ts` & `apps/web/src/__tests__/setup/*.ts` (`13` modules `< 350` L) | Refactoring (`2,951 -> 48` L) | Modular domain split (`aiModelsAndToolsMockHandlers.ts`, `assistantAndInboxMockHandlers.ts`, `authAndBootstrapMockHandlers.ts`, `autonomyTriggersAndWorkflowsV2Handlers.ts`, `finopsAndGatesMockHandlers.ts`, `mockBackendState.ts`, `openApiRequestValidator.ts`, `orchestrationRunsMockHandlers.ts`, `orgUnitsMutationsHandlers.ts`, `orgUnitsReadAndInviteHandlers.ts`, `orgUnitsScopeHelpers.ts`, `transportAndOpenApiValidator.ts`, `workspacesAndCatalogMockHandlers.ts`) + *Fail-Closed* mode validated against `packages/api-client/openapi.json`. |
| `apps/web/src/__tests__/vitest-transport-fail-closed-openapi.test.ts` & `zero-dead-buttons-and-silent-catches-audit.test.tsx` | Creation / Modification | Proves in `5/5` tests immediate rejection of a non-existent route, a non-UUID identifier (`"ws-1"`) on `format: "uuid"`, a missing `required` field, and an undeclared field on `additionalProperties: false` (`SecretInputPayload`), with zero `return jsonResponse({})`. |
| `packages/orcia-core/src/orcia_core/**` & `apps/api/src/orcia_api/**` | Modification | Removal of implicit RAM fallbacks (`sql_reflexive_sessions.py`, `cognitive_impact_service.py`, `sql_user_preferences.py`, `sql_workflows_v2.py`), Composition Root hardening (`core_and_lifespan.py`, `orchestration_and_settings.py`, `reflexive_execution.py`), and `reflexive_execution.py` schema + `openapi.json` `0-diff`. |
| `tests/integration/test_composition_root_zero_ram_silo_postgres18.py` | Creation | Boots `create_app()` via `app.router.lifespan_context(app)` against `testcontainers` PG18 + Redis 7.4 without `dependency_overrides` or `app.state.*` writes, verifies `db_engine`/`session_maker`/`dbos_uow`, runs the 8 critical flows (`workspaces`, `assistant_folders`, `task_notifications`, `gate_evaluations`, `declarative_pack_bundles`, `wizard_sessions`, `permission_broker_tickets`, `catalog_items`), verifies via PG18 `SELECT`, and revalidates after cold restart on `app2`. |
| `tests/unit/test_integration_no_manual_app_state_audit.py` & `tests/unit/test_zero_orphan_sql_adapters_audit.py` | Creation | AST audits proving absence of `app.state.*` mutations (except `$0` `http_client`/`otp_email_sink`) and `dependency_overrides` in `tests/integration/**/*.py`, as well as actual wiring of `100 %` of the `78` SQL adapters `_internal/{sql_,_sql_}*.py` in `apps/api` / `apps/worker` (`0` orphans). |
| `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py`, `tests/integration/api/test_story_*.py`, `tests/integration/test_http_vertical_day0_and_agents_postgres18.py`, `tests/integration/test_real_containers.py` | Modification | Removal of `app.state.*` workarounds at Layer 2, explicit PG18 workspace creation prior to assistant folder creation, and alignment of the `PermissionBroker` seed counter (`10` policies including the `4` fallbacks from `Story 22.3`). |
| `.github/workflows/ci.yml` & `.github/workflows/e2e.yml` | Creation / Modification | Complete 4-blocking-job GitHub Actions CI pipeline (`static-and-contracts`, `python-unit-evals-security`, `python-integration-pg18` with `coverage combine` `>= 90 %`, `playwright-e2e-sharded` `4` shards `--retries=0 --timeout=35000` + `pnpm site:check`). |

### 3.2 Quantitative Results, Metrics & Quality
- **Combined `packages/orcia-core` coverage**: **`92.34 %`** (`23,410` statements, `1,211` missed; `5,302` branches, `796` partial; `132` files at `100 %` — Pass 1 `unit+contract+conformance+evals+security` combined with Pass 2 `tests/integration`, `--cov-fail-under=90` threshold met).
- **`apps/web/src/__tests__/setup/*.ts` line counts**: `vitest.setup.ts` reduced to **`48`** lines; all **`13`** modules under `apps/web/src/__tests__/setup/` are **`<= 346`** lines (`86` to `346` L, all `< 350` L).
- **Static quality & CI**:
  - `.venv/bin/ruff check . && .venv/bin/ruff format --check .`: **PASS** (`0` errors, `1,238` formatted files).
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker` (+ new AST/integration tests): **PASS** (`Success: no issues found in 516 source files`).
  - `.venv/bin/lint-imports`: **PASS** (`Contracts: 5 kept, 0 broken`, `596` files analyzed).
  - `.venv/bin/python scripts/export_openapi.py --check`: **PASS** (`0-diff`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **PASS** (`0 findings`).
  - `pnpm turbo run lint typecheck test --force`: **PASS** (`9/9` tasks succeeded in `47.539 s`: `@orcia/api-client` `2` files / `13` tests, `@orcia/ui` `26` files / `110` tests, `@orcia/web` `51` files / `190` tests including `vitest-transport-fail-closed-openapi.test.ts` `5/5`, totaling `313/313` JS/TS tests).
  - `pnpm site:sync && pnpm site:check` + `scripts/check_implementation_docs.py`: **PASS**.

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a (`pytest` unit & AST audits)**:
  - `tests/unit/test_integration_no_manual_app_state_audit.py` + `tests/unit/test_zero_orphan_sql_adapters_audit.py`: **`3/3` passed** (`78/78` SQL adapters wired, `0` overrides/`app.state.*` tampering).
  - Combined suites Pass 1a (`356` passed) + Pass 1b (`402` passed) + Pass 1c (`contract` + `conformance` + `evals` + `security`, `137` passed): **`895/895` passed**.
- **Layer 1b (`Vitest` *Fail-Closed* OpenAPI)**: **`313/313` JS/TS tests passed** (`@orcia/web` `190/190` including `5/5` in `vitest-transport-fail-closed-openapi.test.ts`).
- **Layer 2 (`testcontainers` PG18 + Redis)**:
  - `tests/integration/test_composition_root_zero_ram_silo_postgres18.py`: **`1/1` passed** (real `create_app()` via lifespan without overrides, `8/8` tables verified via PG18 `SELECT` + `app2` cold restart).
  - Entire `tests/integration/api/` (**`49/49` passed**) + `tests/integration/test_*.py` (**`31/31` passed**): **`80/80` passed** (`975/975` Python tests across the pyramid, combined coverage **`92.34 %`**).
- **Layers 3 & 4 (OpenAPI Contracts / Evals / Security)**: included in Pass 1c (**`137/137` passed**, `Schemathesis` + `0-diff` + RBAC/Observer guards).
- **Layer 5 (Playwright E2E CI)**: `.github/workflows/{ci,e2e}.yml` workflows aligned on `4`-shard sharding (`--retries=0 --max-failures=0 --timeout=35000`), JSON merging, and `pnpm site:check` ahead of the full `Story 22.9` campaign.
- **GitNexus (`gitnexus_detect_changes({scope: "all"})`)**: refreshed index (`36,947` nodes, `66,114` edges, `1,725` flows) — `18` modified symbols, `23` affected flows across `24` files, `critical` risk level tied to the Composition Root (`initialize_app_services`) and fully covered by `testcontainers` PG18 tests.
