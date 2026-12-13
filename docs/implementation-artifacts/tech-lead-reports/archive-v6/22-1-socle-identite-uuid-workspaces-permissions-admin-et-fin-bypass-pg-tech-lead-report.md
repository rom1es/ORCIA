# Story 22.1 — UUIDv7 Workspace Identity Foundation, `PLATFORM_ADMIN` Permissions & Removal of `marc` Degraded Mode / PG Bypass

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `22-1-socle-identite-uuid-workspaces-permissions-admin-et-fin-bypass-pg` (`Epic 22` — Wave 0)
- **Capability(ies)**: `CAP-011`, `CAP-022`, `CAP-050`, `CAP-067`, `CAP-072`, `CAP-076`, `CAP-080`, `CAP-180` (primary `failed_e2e` anchors); cross-cutting impact on `CAP-001`, `CAP-004`, `CAP-020`, `CAP-021`, `CAP-023`, `CAP-030`..`CAP-033`, `CAP-061`, `CAP-081` — classification: `feature`
- **Author / Context**: `bmad-architect-worker` (Story 21.9 pre-implementation initialization) — Resolves remediation streams **`REM-01`**, **`REM-02`**, and **`REM-07`** (`synthese-remediation-sally-winston-epic-21.md`). Covers `FR-3`, `FR-14`, `FR-21`, `FR-23`, `FR-28`, `FR-33`, `FR-34`, `AD-1`, `AD-6`, `AD-19`, `AD-21`, `UJ-1`, `UJ-5`, `UJ-6`, `UJ-9`, `UJ-10`, `UJ-13`, `UJ-14`, `UJ-17`, `UJ-18`.
- **Associated Commits**: `Pending implementation (initialized on 575cf4a)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Identity schism `"ws-1"` vs `UUIDv7` & loss of `slug` (`REM-01`, `7` direct cascading failures)**:
  - In `apps/web/src/components/platformSetupStore.tsx:839-888`, `createWorkspace` generates a synthetic browser-side identifier `"ws-${workspaces.length + 1}"` (`"ws-1"`) and builds the local state item **without passing `slug: input.slug`**.
  - On the server side, `sql_platform_setup_relational_sync.py:259-260` recomputes the slug from the name (`'Espace E2E Comptabilité'` $\rightarrow$ `'espace-e2e-comptabilit'` instead of `'espace-e2e-compta'`), while the UI sync swallows rejections with `.catch(() => undefined)`.
  - Subsequently, `WorkspaceSourcesRagTab.tsx:42,161` and `features/workspaces/index.tsx:321-356` send `"ws-1"` to `/api/v1/workspaces/ws-1/datasources` and `/api/v1/workspaces/ws-1/dna/*`, which require a strict `UUID` (`ResourceNotFoundError` **HTTP 404** on `POST` and **HTTP 422** on `dna_and_glossary.py:65`, while `GET` silently returns `[]`).
- **False `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejections for `PLATFORM_ADMIN` (`REM-02`, `4` failures)**:
  - When creating a BU/Team/Workspace after Day 0 initialization, `_bootstrap_evaluator_sync.py:95-125` only registers an explicit `WorkspaceMembershipEntity` on `"ws-1"`, and `sync_evaluator_topology_from_pg` (`_finops_scope_guards.py:114-129`) inserts `WorkspaceEntity(id=ws.pgWorkspaceId)` without membership.
  - In `MatrixPermissionEvaluator.resolve_workspace_access` (`evaluator.py:184-211`), any `PLATFORM_ADMIN` without direct membership receives `role="OBSERVER"`, `access_mode="READ_ONLY_OBSERVER"`, `access_origin="GLOBAL_ADMIN"`. The routers `gates.py:118` and `executions_trace.py:97-100` apply this resolution and reject `PLATFORM_ADMIN` actions with **`HTTP 403`**!
- **`AUTH-01` remnants / `"marc"` identity / `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` flag (`REM-07`)**:
  - `CockpitHumanLedGovernanceSection.tsx:54,112,157,177,208,243` and `features/cockpit/index.tsx:155` still hardcode the `"marc"` persona instead of using the JWT identity from `useAuthSessionStore`.
  - `get_accostage_service` (`dependencies/portal_and_assistant.py:59-70`) hardcodes `orcia_env="local"` and `expected_bootstrap_token="orcia-day0-bootstrap-token"` instead of reading injected application settings.
  - `_auth_session_routes.py:46-47`, `enterprise_connectors.py:86-87`, and `autonomy_contracts.py:261` still expose `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`, allowing silent fallback to RAM.
- **Associated E2E failures & archived PNG screenshots (`7` direct E2E failures)**:
  - `07-spaces-org-and-workspace-persistence.spec.ts` (`desktop-cockpit`, fail): `workspaces` = `0` rows for `slug = 'espace-e2e-compta'` — [PNG](../e2e-campaign-epic-21/screenshots/07-spaces-org-and-workspace-persistence/desktop-cockpit--bu-equipe-espace-crees-par-l-ui-sont-persistes-cote-api-et-survivent-a-un-f5--failed.png)
  - `17-workspace-sources-codegraph-dna-and-ontology.spec.ts` #1 (`desktop-cockpit` & `mobile-companion`, 2 fails): `workspace_datasources` = `0` rows (`404` on `"ws-1"`) — [Desktop PNG](../e2e-campaign-epic-21/screenshots/17-workspace-sources-codegraph-dna-and-ontology/desktop-cockpit--rattachement-source-code-fraicheur-sha-256-webhook-outils-codegraph-lecture-seule-et-sur--failed.png) · [Mobile PNG](../e2e-campaign-epic-21/screenshots/17-workspace-sources-codegraph-dna-and-ontology/mobile-companion--rattachement-source-code-fraicheur-sha-256-webhook-outils-codegraph-lecture-seule-et-sur--failed.png)
  - `19-orchestration-whatif-replay-and-gates.spec.ts` #2 (`desktop-cockpit` & `mobile-companion`, 2 fails): `POST /api/v1/gates/deterministic/evaluate` -> `403` — [Desktop PNG](../e2e-campaign-epic-21/screenshots/19-orchestration-whatif-replay-and-gates/desktop-cockpit--validation-deterministe-sandbox-validation-agentique-orthogonale-revue-humaine-par-decou--failed.png) · [Mobile PNG](../e2e-campaign-epic-21/screenshots/19-orchestration-whatif-replay-and-gates/mobile-companion--validation-deterministe-sandbox-validation-agentique-orthogonale-revue-humaine-par-decou--failed.png)
  - `21-assistant-citations-v5-audit-help-showcase.spec.ts` #1 (`desktop-cockpit` & `mobile-companion`, 2 fails): `POST /api/v1/executions/reflexive` -> `403` — [Desktop PNG](../e2e-campaign-epic-21/screenshots/21-assistant-citations-v5-audit-help-showcase/desktop-cockpit--creation-de-dossier-reponse-avec-citations-verifiees-verrouillage-d-ecriture-directe-et---failed.png) · [Mobile PNG](../e2e-campaign-epic-21/screenshots/21-assistant-citations-v5-audit-help-showcase/mobile-companion--creation-de-dossier-reponse-avec-citations-verifiees-verrouillage-d-ecriture-directe-et---failed.png)

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `MatrixPermissionEvaluator` (`packages/orcia-core/src/orcia_core/permissions/evaluator.py:51-361`): **`impactedCount: 18`**, risk **`MEDIUM`** (`direct: 9` — `catalog/{__init__,service}.py`, `orchestration/{control_center,run_lock_service,seeds}.py`, `permissions/{__init__,_default_service,broker,service}.py`; `d=2: 5`, `d=3: 4`).
  - `resolve_workspace_access` (`packages/orcia-core/src/orcia_core/permissions/evaluator.py`): **`impactedCount: 287`**, risk **`CRITICAL`** (`direct: 122`, `d=2: 124`, `d=3: 41`, `processes_affected: 33`, `modules_affected: 18` including `Orchestration`, `Routers`, `Permissions`, `Bootstrap`, `Gates`).
  - `createWorkspace` (`apps/web/src/components/platformSetupStore.tsx:839-888`): **`impactedCount: 358`**, risk **`CRITICAL`** (`direct: 182`, `d=2: 135`, `d=3: 41`, `processes_affected: 51`, `modules_affected: 20`).
- **Affected PostgreSQL 18 Tables**: `workspaces`, `org_units`, `workspace_memberships`, `workspace_datasources`, `gate_evaluations`, `reflexive_execution_sessions`, `users`.
- **Refactoring Opportunities & File Size Control**:
  - Remove the dual `"ws-N"` vs `UUIDv5` logic (`resolve_workspace_uuid_or_setup_key` / `ws-\d+` workarounds) in favor of a single `UUIDv7` identifier assigned by the API upon Workspace creation.
  - Unify the `PLATFORM_ADMIN` access check across `STANDARD` vs `CONFIDENTIAL_RESTRICTED` spaces inside `MatrixPermissionEvaluator.resolve_workspace_access` (rather than scattered workarounds in `_finops_auth_guards.py` vs `gates.py`).
  - Split `platformSetupStore.tsx` if its line count exceeds `400` lines after removing `"ws-N"` plumbing.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- The `workspaces`, `org_units`, `workspace_memberships`, and `workspace_datasources` tables already exist in migrations `0002`..`20261114_1801`.
- No destructive migration required; verify uniqueness and indexing of `workspaces.slug` and ensure no blocking constraint prevents `POST /api/v1/workspaces` from inserting a `UUIDv7` + exact user-supplied `slug` (additive migration only if a uniqueness constraint by `org_unit_id, slug` were missing).

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/permissions/evaluator.py` (`MatrixPermissionEvaluator.resolve_workspace_access`):
  - A `PLATFORM_ADMIN` acting on a `STANDARD` workspace (without an explicit `X-Orcia-Access-Mode: READ_ONLY_OBSERVER` header) retains governed contributor/admin access; they only switch to `READ_ONLY_OBSERVER` on a `CONFIDENTIAL_RESTRICTED` workspace without delegation or upon explicit observer mode request.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py` & `_bootstrap_evaluator_sync.py`:
  - Preserve `ws.slug` verbatim (when non-empty and matching `^[a-z0-9-]+$`) without overwriting it with a truncated transliteration of the name.
  - Register an owner `WorkspaceMembershipEntity` for the creator/admin on the real PG18 UUID as soon as the workspace is created.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/` (`org_and_workspaces.py` / `workspace_datasources.py` / `dna_and_glossary.py` / `gates.py` / `executions_trace.py`):
  - Have `POST /api/v1/workspaces` immediately return the complete entity with its `id` (`UUIDv7`) and exact `slug` persisted in PG18.
  - Remove all `ws-\d+` workarounds in routers and require a valid `UUID` (returning an explicit RFC 9457 error on `404`/`422`).
- `apps/api/src/orcia_api/dependencies/portal_and_assistant.py`:
  - In `get_accostage_service`, inject `orcia_env` and `bootstrap_token` from centralized settings (`ORCIA_ENV` / `ORCIA_BOOTSTRAP_TOKEN`) with strict rejection of a default secret outside `local`.
- Completely purge `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` from `_auth_session_routes.py`, `enterprise_connectors.py`, and `autonomy_contracts.py` (fail-fast `HTTP 503` if the PG18 engine is not initialized at the Composition Root).
- Regenerate `@orcia/api-client` (`0-diff`) if the workspace creation response contract changes.

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `apps/web/src/components/platformSetupStore.tsx`:
  - Remove `"ws-${workspaces.length + 1}"` generation in `createWorkspace` (`L846`); await the synchronous response from `POST /api/v1/workspaces`, propagate `slug: input.slug`, and store the server-returned `UUIDv7` everywhere (`WorkspaceSourcesRagTab.tsx`, context selector, `/workspaces/$wsId/sources` navigation).
  - Remove `.catch(() => undefined)` on workspace creation/update and surface all RFC 9457 errors to the UI.
- `apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx` & `apps/web/src/features/cockpit/index.tsx`:
  - Replace all hardcoded occurrences of `"marc"` (`L54,112,157,177,208,243` and `L155`) with the current authenticated user from `useAuthSessionStore` (zero persona fallback outside unit tests).

### 2.5 Impact Analysis Across the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python) & Layer 1b (TS/Vitest)**: unit tests on `MatrixPermissionEvaluator` (`PLATFORM_ADMIN` on `STANDARD` vs `CONFIDENTIAL_RESTRICTED` vs `READ_ONLY_OBSERVER` header), exact preservation of `slug`, removal of `"ws-1"` and `"marc"` in `platformSetupStore` and `cockpit`.
- **Layer 2 (`HTTP FastAPI ➔ PG18`)**: `POST /api/v1/workspaces` $\rightarrow$ `SELECT id, slug FROM workspaces` + `workspace_memberships`; `POST /api/v1/workspaces/{uuid}/datasources`; `POST /api/v1/gates/deterministic/evaluate` & `POST /api/v1/executions/reflexive` as `PLATFORM_ADMIN` without false `403`.
- **Layer 3 (`OpenAPI 3.1 0-diff`, `Schemathesis`, `lint-imports`)**: `0-diff` SDK validation and `5 contracts kept, 0 broken`.
- **Security / Red-Team Layer (`tests/security/`)**: verify that `READ_ONLY_OBSERVER` (explicit header or actual observer) remains blocked with `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`, that no `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` bypasses PG18, and that `CONFIDENTIAL_RESTRICTED` without delegation remains isolated.
- **Layer 5 (Playwright E2E)**: targeted green status for `07-spaces-org-and-workspace-persistence.spec.ts`, `17-workspace` #1, `19-orchestration` #2, and `21-assistant` #1 (with `F5` and PG18 `SELECT`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspaces.py` | Creation | PG18 adapter `create_workspace_on_postgres18` (`UUIDv7`, exact `slug` via `resolve_exact_workspace_slug`, `PLATFORM_ADMIN` owner membership, and `platform_settings` sync). |
| `packages/orcia-core/src/orcia_core/bootstrap/__init__.py` | Modification | Public export of `WorkspaceCreationRecord`, `create_workspace_on_postgres18`, and `resolve_exact_workspace_slug`. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py` | Modification | Exact preservation of `ws.slug` (`^[a-z0-9-]+$`) and idempotent creation of `PLATFORM_ADMIN` `workspace_memberships`. |
| `packages/orcia-core/src/orcia_core/permissions/evaluator.py` | Modification | `MatrixPermissionEvaluator.resolve_workspace_access`: `PLATFORM_ADMIN` on `STANDARD` $\rightarrow$ `CONTRIBUTOR_ACTION_REQUIRED` (`GLOBAL_ADMIN`), `CONFIDENTIAL_RESTRICTED` without delegation $\rightarrow$ `None`, `OBSERVER` $\rightarrow$ `READ_ONLY_OBSERVER`. |
| `apps/api/src/orcia_api/schemas/auth_and_org.py` | Modification | Added `WorkspaceCreateRequest` and `WorkspaceCreateResponse` schemas (`UUIDv7` + `slug` + evaluated permissions). |
| `apps/api/src/orcia_api/routers/org_and_workspaces.py` | Modification | PG18-persisted `POST /api/v1/workspaces` route returning `UUIDv7` + exact `slug`, with `enforce_observer_headers_guard` and evaluator update. |
| `apps/api/src/orcia_api/routers/_finops_scope_guards.py` | Modification | Removed `resolve_workspace_uuid_or_setup_key` / `ws-\d+` workaround, added strict `validate_uuid` validation, and synced PG18 memberships in `sync_evaluator_topology_from_pg`. |
| `apps/api/src/orcia_api/dependencies/portal_and_assistant.py` | Modification | Injected `ORCIA_ENV` / `ORCIA_BOOTSTRAP_TOKEN` into `get_accostage_service` with strict rejection of default secret outside `local`/`test`. |
| `apps/api/src/orcia_api/dependencies/` (`_core_providers.py`, `orchestration_and_settings.py`, `reflexive_execution.py`) & `apps/api/src/orcia_api/routers/` (`24` routers/helpers including `gates.py`, `executions_trace.py`, `workflow_triggers.py`, `workspace_datasources.py`, `autonomy_contracts.py`, `enterprise_connectors.py`, `_auth_session_routes.py`, etc.) | Modification | Complete purge of `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`, removal of `ws-\d+` workarounds (`validate_uuid` validation also added on `/api/v1/webhooks/triggers/{trigger_id}`), and alignment of `sync_evaluator_topology_from_pg` on `gates.py` / `executions_trace.py`. |
| `packages/api-client/` (`openapi.json`, `src/domains/authAndShell.ts`, `src/generated/auth_and_org.ts`, `src/generated/schema.ts`) | Modification (generated) | OpenAPI 3.1 `0-diff` regeneration with `createWorkspace` (`POST /api/v1/workspaces`). |
| `packages/ui/src/primitives/WorkspaceControlCenter.tsx` | Modification | Support for workspace `slug` propagation and typing. |
| `apps/web/src/components/platformSetupWorkspaces.ts`, `platformSetupGovernanceActions.ts`, `platformSetupHydration.ts`, `platformSetupOrgAndGovernance.ts`, `platformSetupStore.tsx` | Creation / Refactoring / Modification | Modular split of `platformSetupStore.tsx`, removal of `"ws-${workspaces.length + 1}"`, async await of `POST /api/v1/workspaces` (`createWorkspaceViaServer`), exact `slug` propagation, removal of `.catch(() => undefined)`, and guard against `DAY0_CLEAN_RESET` overwrite after user mutation. |
| `apps/web/src/features/cockpit/` (`index.tsx`, `CockpitHumanLedGovernanceSection.tsx`, `CockpitRunsSection.tsx`) | Modification / Creation | Removal of all hardcoded occurrences of `"marc"`, actor resolution from `useAuthSessionStore`, split of `CockpitRunsSection.tsx`. |
| `apps/web/src/features/workspaces/` (`CreateWorkspaceCard.tsx`, `WorkspaceStudioCardsAndDetailView.tsx`, `index.tsx`) & `apps/web/src/routes/wizards.tsx` | Modification | RFC 9457 error surfacing without `.catch(() => undefined)`, propagation of `slug` and `activeHat`. |
| `tests/unit/test_story_22_1_workspaces_permissions_and_bootstrap.py`, `tests/integration/test_story_22_1_workspaces_permissions_pg18.py`, `tests/security/test_story_22_1_security_guards.py`, `apps/web/src/__tests__/story-22-1-workspace-uuid-and-identity.test.tsx` | Creation | New Story 22.1 validation harnesses covering Layers 1a, 1b, 2 (`testcontainers` PG18), and Security. |
| `tests/unit/test_story_17_2_pg_guard_and_reconcilers.py`, `tests/contract/test_openapi_contract.py`, `apps/web/src/__tests__/vitest.setup.ts`, `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modification | Realignment on `ORCIA_ENABLE_PG_SESSION_MAKER="1"`, `.env` isolation without `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC`, mock `POST /api/v1/workspaces` returning a synthetic `UUIDv7` + `slug`, removal of `"ws-1"` in shell/workspace tests. |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage (targeted Story 22.1)**:
  - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspaces.py`: **`93 %`** (`100` statements, `3` missed across unit + security + PG18 Story 22.1 runs).
  - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py`: **`96 %`** (`128` statements, `3` missed in `tests/unit`).
  - `packages/orcia-core/src/orcia_core/permissions/evaluator.py`: **`96 %`** (`158` statements, `3` missed in `tests/unit`).
  - Note: global `--cov=packages/orcia-core` across `tests/unit tests/security tests/evals` alone stands at `84.24 %` (`sql_*.py` adapters are exercised in `tests/integration/` against PostgreSQL 18).
- **Static quality & Architecture**:
  - `.venv/bin/ruff check . && .venv/bin/ruff format --check .`: **`0` errors** (`All checks passed!`, `1150 files already formatted`).
  - `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker`: **`0` errors** (`Success: no issues found in 480 source files`).
  - `.venv/bin/lint-imports`: **`5 contracts kept, 0 broken`** (`562` files, `4025` dependencies analyzed).
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff`** (`OpenAPI 3.1` & TS SDK synchronized).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **`0` findings** (`"ok": true`).
  - `pnpm turbo run lint typecheck test`: **`9/9` green tasks** (`@orcia/api-client` `13/13`, `@orcia/ui` `110/110`, `@orcia/web` `156/156` across `39/39` files).
  - `gitnexus_detect_changes({scope: "all", repo: "/home/romain/Documents/Projects/ORCIA"})`: `changed_count: 151`, `affected_count: 370`, `changed_files: 52`, `risk_level: "critical"` (consistent with cross-cutting refactoring of `evaluator.py`, `platformSetupStore.tsx`, and FastAPI routers).

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a (Python unit tests)**: `.venv/bin/pytest tests/unit tests/security tests/evals -q` $\rightarrow$ **`806/806` green tests** (including `6/6` in `test_story_22_1_workspaces_permissions_and_bootstrap.py` and `4/4` in `test_story_17_2_pg_guard_and_reconcilers.py`).
- **Layer 1b (TypeScript / Vitest + `F5` survival)**: `pnpm turbo run lint typecheck test` $\rightarrow$ **`156/156`** (`apps/web`, including `3/3` in `story-22-1-workspace-uuid-and-identity.test.tsx` with `unmount()`/`render()` cycle and `26/26` in `i18n-and-shell.test.tsx`), **`110/110`** (`packages/ui`), **`13/13`** (`packages/api-client`).
- **Layer 2 (HTTP Integration $\rightarrow$ real PostgreSQL 18 `testcontainers`)**:
  - `.venv/bin/pytest tests/integration/test_story_22_1_workspaces_permissions_pg18.py tests/integration/api/test_story_17_2_org_units_hierarchy_postgres18.py tests/integration/api/test_story_18_1_workspace_sources_postgres18.py tests/integration/test_http_vertical_day0_and_agents_postgres18.py -q` $\rightarrow$ **`8/8` green tests**, validating `POST /api/v1/workspaces` (`UUIDv7` + exact `slug` + `PLATFORM_ADMIN` `workspace_memberships` verified via `SELECT`), `POST /api/v1/workspaces/{uuid}/datasources`, `POST /api/v1/gates/deterministic/evaluate` (`200`), and `POST /api/v1/executions/reflexive` (`200`/`201`) under `PLATFORM_ADMIN`, as well as `403 ERR_OBSERVER_MODE_READ_ONLY` rejection under explicit header and real `OBSERVER` JWT.
- **Layer 3 (Contracts & Architecture)**: `export_openapi.py --check` (`0-diff`) & `lint-imports` (`5/5` contracts kept). Note: during `tests/contract/test_openapi_contract.py` execution, `test_openapi_client_zero_diff_gate` passes; `test_schemathesis_openapi_contract_compliance` still fails on a pre-existing defect outside Story 22.1 scope (`POST /api/v1/executions/reflexive`: `StartReflexiveExecutionRequest.step_delay_ms <= 5000` vs `ReflexiveRuntimeConfig.step_delay_ms <= 500`), while `/api/v1/webhooks/triggers/{trigger_id}` was secured via `validate_uuid`.
- **Security Layer (`tests/security/`)**: `test_story_22_1_security_guards.py` $\rightarrow$ `422` rejection on `"ws-1"`, `403 ERR_OBSERVER_MODE_READ_ONLY` rejection for `OBSERVER` JWT and `X-Orcia-Access-Mode: READ_ONLY_OBSERVER` header, strict isolation of `CONFIDENTIAL_RESTRICTED` workspaces without delegation (`403 ERR_SCOPE_ACCESS_DENIED`).
- **Day 0 Reset (`infra/scripts/maintenance/09_reset_db_first_boot.py --dry-run`)**: executed successfully (`cleared_tables=72, deleted_rows=20, remaining_users=0, remaining_org_units=0, remaining_workspaces=0`).
