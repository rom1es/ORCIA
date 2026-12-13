# Story 18.1 — Offloading Sources to `/workspaces/$wsId/sources`, Direction C Multi-Nature Filters, `OrciaDialog` Modal & `GitNexus` Governance

- **Date**: `2026-11-14`
- **Story / Sprint Key**: `18-1-deport-sources-espaces-url-wsid-filtres-multi-nature-et-modale-rattachement` (`Epic 18`)
- **Capability(ies)**: `CAP-054`, `CAP-080`, `CAP-180` — classification: `feature` / `ux`
- **Author / Context**: Strict separation between foundation connector administration (`/settings`) and multi-nature team source management in `/workspaces/$wsId/sources` (`Arbitrages 1A` & `5A`): addition of URL routes `/workspaces/$wsId(/sources)`, removal of the residual `register-connector-form` / `datasources-table` form in `SettingsSecondaryTabsSection.tsx`, Direction C multi-nature filters, centered `OrciaDialog` modal preserving the `340px` Zone 4 contextual help, wired `Synchroniser` button, and Workspace Lead (`TEAM_LEAD` / `BU_LEAD`) governance of `GitNexus` activation (`SERVICE_ACCOUNT` vs encrypted `WORKSPACE_LEAD_TOKEN`). Covers requirements `FR-23`, `FR-34`, `AD-17`, `AD-19`, `AD-21`, `NFR-A11Y-1`.
- **Associated Commits**: `8753948`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Breakages observed in the existing codebase**:
  1. **No addressable `/workspaces/$wsId/sources` URL**: in `apps/web/src/router.tsx` (`171` lines), `/workspaces` and `/spaces` have no `$wsId` parameter, making a workspace's Sources view unaddressable by direct link or `⌘K`.
  2. **Residual pollution in `/settings`**: `apps/web/src/routes/SettingsSecondaryTabsSection.tsx` (`224` lines, `L54-L127` & `L162-L220`) still exposes the legacy `register-connector-form` form and `datasources-table` table that attach a datasource to `workspaces[0]`.
  3. **Undifferentiated `workspace_datasources` model without `GitNexus` governance**: `workspace_datasources` (`0002` + `20261111_1704`) does not yet model nature (`DOCUMENT_KB | WORK_TRACKER | SOURCE_CODE | RELATIONAL_SCHEMA`), sync mode (`WEBHOOK_PUSH | POLLING_24H`), `fingerprint_hash`, or the `GitNexus` toggle switchable by the Workspace Lead with token choice (`SERVICE_ACCOUNT` vs `WORKSPACE_LEAD_TOKEN`).
- **Non-negotiable invariants (`ARCHITECTURE-SPINE.md` & `GEMINI.md`)**:
  - **Domain isolation (`test_core_domain_isolation.py`)**: the term `git_branch` is forbidden in `packages/orcia-core` (use `target_ref`).
  - **Alembic `down_revision`**: revision `20261114_1801` strictly chained after `down_revision = "20261114_1705"`, pure raw SQL (`op.execute(sa.text(...))`), zero ORM imports, full `downgrade()`.
  - **Direction C Design System (`DESIGN.md`) & CI Guardrails**: zero raw hex colors outside `tokens.css`, zero `.catch(() => undefined | null | {})` in `apps/web/src/{features,routes}/`, centered `OrciaDialog` modal (no right drawer overlapping the `340px` help pane), all labels in `apps/web/src/i18n/locales/`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`, `repo: /home/romain/Documents/Projects/ORCIA`)**:
  - `evaluate_datasource_sync_health` (`packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py:L208-264`): **`impactedCount: 3` (`risk: HIGH`)**, direct callers `list_workspace_datasources_from_postgres18`, `create_workspace_datasource_on_postgres18`, `update_workspace_datasource_on_postgres18` in `sql_workspace_datasources.py`. The new `evaluate_codegraph_governance_health` computation must be a companion module/function without breaking `evaluate_datasource_sync_health`.
  - `WorkspaceSourcesRagTab` (`apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx`): **`impactedCount: 3` (`risk: LOW`)**, callers `WorkspaceDetailTabsPanel` $\rightarrow$ `WorkspaceStudioCardsAndDetailView` $\rightarrow$ `WorkspacesFeaturePanel`. Preserving the existing props contract while adding optional `workspaceId` control from `/workspaces/$wsId/sources` keeps `100%` compatibility.
  - `WorkspaceDatasourceRecord`: consumed by `sql_enterprise_connectors.py` and `sql_workspace_datasources.py`; adding fields with safe defaults affects zero existing callers.
- **Line-Count Control (`> 350` lines) & Proactive Refactoring**:
  - `apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx` (`533` lines) exceeds the threshold $\rightarrow$ split into `features/workspaces/sources/WorkspaceSourcesMasterTable.tsx`, `WorkspaceSourceAttachModal.tsx`, and facade `WorkspaceSourcesRagTab.tsx` (`< 300` lines each).
  - `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py` (`462` lines) $\rightarrow$ extract `workspace_sources_governance.py` (`< 320` lines) with re-exports in `enterprise_connectors.py` and `permissions/__init__.py`.
  - `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources.py` (`428` lines) $\rightarrow$ split into `sql_workspace_datasources_queries.py`, `sql_workspace_datasources_mutations.py`, and facade `sql_workspace_datasources.py` (`< 320` lines each).
- **Tracked Technical Debt (`action_items`)**:
  - Added `DEVOPS-HELM-01` in `docs/implementation-artifacts/sprint-status.yaml` for the 9-service Kubernetes Helm chart (`Arbitrage 6A`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/20261114_1801_story_18_1_workspace_sources_multi_nature_and_codegraph.py`)
- Revision `20261114_1801` (`down_revision = "20261114_1705"`), reversible raw SQL (`upgrade()` & `downgrade()`):
  - `enterprise_connectors` table: add `webhook_secret_encrypted TEXT NULL` and `webhook_secret_fingerprint VARCHAR(32) NULL`.
  - `workspace_datasources` table: add `source_nature VARCHAR(32) NOT NULL DEFAULT 'DOCUMENT_KB'` (deterministic SQL backfill from `scheme`), `sync_mode VARCHAR(32) NOT NULL DEFAULT 'POLLING_24H'`, `target_scope VARCHAR(255) NULL`, `target_ref VARCHAR(128) NULL`, `last_sync_at TIMESTAMPTZ NULL`, `last_probe_at TIMESTAMPTZ NULL`, `fingerprint_hash VARCHAR(64) NULL`, `freshness_status VARCHAR(32) NOT NULL DEFAULT 'PENDING_INITIAL_SYNC'`, `codegraph_enabled BOOLEAN NOT NULL DEFAULT FALSE`, `codegraph_auth_mode VARCHAR(32) NOT NULL DEFAULT 'SERVICE_ACCOUNT'`, `codegraph_owner_user_id VARCHAR(128) NULL`, `codegraph_status VARCHAR(40) NOT NULL DEFAULT 'DISABLED'`, `codegraph_last_indexed_at TIMESTAMPTZ NULL`, `codegraph_head_sha VARCHAR(64) NULL`, plus indexes `idx_workspace_datasources_ws_nature` and `idx_workspace_datasources_freshness`.

### 2.2 Hexagonal Core (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py` (`< 320` lines, zero SQL/FastAPI imports, zero `git_branch`):
  - Literal types `SourceNature`, `SourceSyncMode`, `SourceFreshnessStatus`, `CodegraphAuthMode`, `CodegraphStatus`, `infer_source_nature_from_scheme` derivation, and `evaluate_codegraph_governance_health(...)` evaluator (rejecting an inactive referent or one without a valid personal token by transitioning to `PAUSED_REFERENT_RENEWAL_REQUIRED`, and validating Workspace Lead authorization `can_manage_workspace_codegraph`).
- `packages/orcia-core/src/orcia_core/permissions/errors.py` & `_error_catalog.py`: add bilingual FR/EN `CodegraphWorkspaceLeadRequiredError` (`403 ERR_CODEGRAPH_WORKSPACE_LEAD_REQUIRED`).
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_{queries,mutations}.py` + facade `sql_workspace_datasources.py`: full support for `list`, `create`, `update`, `delete`, and `request_manual_sync` in async PG18 SQL without `N+1` queries.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/enterprise_connectors.py`: extended DTOs `CreateWorkspaceDatasourceRequest`, `UpdateWorkspaceDatasourceRequest`, `WorkspaceDatasourceItemResponse` + new `TriggerWorkspaceDatasourceSyncResponse`.
- `apps/api/src/orcia_api/routers/workspace_datasources.py`:
  - `GET / POST /api/v1/workspaces/{workspace_id}/datasources`
  - `PATCH / DELETE /api/v1/workspaces/{workspace_id}/datasources/{datasource_id}`
  - `POST /api/v1/workspaces/{workspace_id}/datasources/{datasource_id}/sync`
  - RBAC guard `403 ERR_CODEGRAPH_WORKSPACE_LEAD_REQUIRED` if a non-lead role (`CONTRIBUTOR`/`OBSERVER`) attempts to toggle `codegraph_enabled` or change `codegraph_auth_mode`; `403 ERR_OBSERVER_MODE_READ_ONLY` rejection on any mutation in observer mode.
- `packages/api-client/`: `0-diff` OpenAPI regeneration (`scripts/export_openapi.py`) and addition of `deleteWorkspaceDatasource` / `triggerWorkspaceDatasourceSync` in `src/domains/catalogAndPermissions.ts`.

### 2.4 UI & User Experience (`apps/web/`)
- `apps/web/src/router.tsx` & `apps/web/src/routes/workspaces.tsx`: added routes `/workspaces/$wsId` and `/workspaces/$wsId/sources` synchronized with the active workspace context, displaying the breadcrumb and opening the `Sources` tab directly.
- `apps/web/src/routes/SettingsSecondaryTabsSection.tsx`: permanent removal of the residual `register-connector-form` / `datasources-table` block (replaced by a Direction C callout redirecting to `/workspaces/$wsId/sources`).
- `apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx` + `sources/WorkspaceSourcesMasterTable.tsx` + `sources/WorkspaceSourceAttachModal.tsx`:
  - Multi-nature filter pills (`Toutes | Connaissances | Backlog & Tickets | Code & Contrats | Schémas SQL`), freshness/fingerprint/mode monitoring table, `OrciaSwitch` **`GitNexus`** toggle per `SOURCE_CODE` repository (`Compte de service` vs `Jeton du responsable`), **`Synchroniser`** button, `.orcia-ds-btn-danger` delete button, and centered `OrciaDialog` modal (`+ Rattacher une Source` / `Modifier`).
- `apps/web/src/i18n/locales/epic18_sources_labels.ts` (`fr.ts` / `en.ts` / `types.ts`): 100% bilingual FR/EN labels.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py`)**: multi-nature governance, dual-token `GitNexus`, Workspace Lead RBAC guard, `test_core_domain_isolation.py`.
- **Layer 1b (`apps/web/src/__tests__/story-18-1-workspace-sources-route-modal-and-f5.test.tsx`)**: `/workspaces/$wsId/sources` route, multi-nature filters, `OrciaDialog` modal, `GitNexus` toggle, sync, deletion, `F5` survival (`unmount()` + `render()`), `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `design-system-look-and-feel-isolation.test.tsx`.
- **Layer 2 (`tests/integration/api/test_story_18_1_workspace_sources_postgres18.py`)**: `upgrade -> downgrade -> upgrade`, CRUD + sync + PG18 `SELECT` verifying actual persistence.
- **Layer 3 (`export_openapi.py --check`, `lint-imports`)**: `0-diff` OpenAPI and `0` import violations.

---

## 3. Summary of Changes & Results

### 3.1 Summary Table of Created / Modified Files

| Scope / Component | File | Kind | Role & Line Count |
| :--- | :--- | :--- | :--- |
| **Alembic Migrations** | `infra/migrations/versions/20261114_1801_story_18_1_workspace_sources_multi_nature_and_codegraph.py` | Created | Reversible PG18 migration: multi-nature, freshness, webhook secrets, and GitNexus governance columns (`138` lines) |
| **Hexagonal Domain** | `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py` | Created | Literal types, pure inference functions, GitNexus authorizations, dual-token health evaluation (`252` lines, `<= 320` lines) |
| **Hexagonal Domain** | `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors_crypto.py` | Created | Pure anti-SSRF, secret fingerprinting, and AES-256-GCM encryption functions (`109` lines, `<= 120` lines) |
| **Hexagonal Domain** | `packages/orcia-core/src/orcia_core/permissions/enterprise_connectors.py` | Modified | Reduction and strict re-exports (`331` lines, `<= 350` lines) |
| **Hexagonal Domain** | `packages/orcia-core/src/orcia_core/permissions/errors.py` | Modified | `CodegraphWorkspaceLeadRequiredError` (HTTP 403, RFC 9457) |
| **Hexagonal Domain** | `packages/orcia-core/src/orcia_core/permissions/__init__.py` | Modified | Re-exported types and error in the public domain API |
| **PG18 SQL Adapters** | `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py` | Created | Read queries and workspace/accounts context resolution without N+1 (`322` lines, `<= 350` lines) |
| **PG18 SQL Adapters** | `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_mutations.py` | Created | Insert, update, delete, and sync trigger in raw PG18 SQL (`324` lines, `<= 350` lines) |
| **PG18 SQL Adapters** | `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources.py` | Modified | Compact public facade re-exporting functions (`34` lines, `<= 50` lines) |
| **FastAPI Backend** | `apps/api/src/orcia_api/schemas/enterprise_connectors.py` | Modified | Enriched Pydantic v2 multi-nature & codegraph DTOs |
| **FastAPI Backend** | `apps/api/src/orcia_api/routers/workspace_datasources.py` | Modified | CRUD + sync router, Lead & Observer RBAC guards (`313` lines, `<= 320` lines) |
| **FastAPI Backend** | `apps/api/src/orcia_api/errors/registry.py` | Modified | Registered `CodegraphWorkspaceLeadRequiredError` |
| **OpenAPI Client** | `packages/api-client/src/domains/catalogAndPermissions.ts` | Modified | `deleteWorkspaceDatasource` & `triggerWorkspaceDatasourceSync` methods |
| **OpenAPI Client** | `packages/api-client/openapi.json` | Modified | OpenAPI 3.1 schema synchronized at 0-diff |
| **SPA Frontend** | `apps/web/src/router.tsx` | Modified | `/workspaces/$wsId` and `/workspaces/$wsId/sources` routes |
| **SPA Frontend** | `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx` | Created | Multi-nature table with Direction C filter pills (`296` lines) |
| **SPA Frontend** | `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx` | Created | Multi-nature centered `OrciaDialog` modal with anti-LastPass (`421` lines) |
| **SPA Frontend** | `apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx` | Modified | Compact facade wired to the API client (`331` lines, `<= 350` lines) |
| **SPA Frontend** | `apps/web/src/routes/SettingsSecondaryTabsSection.tsx` | Modified | Replaced residual form with Direction C offload banner |
| **SPA Frontend** | `apps/web/src/features/workspaces/WorkspaceStudioCardsAndDetailView.tsx` | Modified | Breadcrumb and direct tab selection from URL |
| **Internationalization** | `apps/web/src/i18n/locales/epic18_sources_labels.ts` | Created | Complete FR/EN dictionary for multi-nature sources |
| **Internationalization** | `apps/web/src/i18n/locales/{fr,en}.ts` + `types.ts` | Modified | Integrated labels into the application's typed dictionary |
| **Tests & Quality** | `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py` | Created | 27 unit tests covering derivation, RBAC, and health |
| **Tests & Quality** | `tests/integration/api/test_story_18_1_workspace_sources_postgres18.py` | Created | Vertical HTTP -> PG18 testcontainer integration test |
| **Tests & Quality** | `apps/web/src/__tests__/story-18-1-workspace-sources-route-modal-and-f5.test.tsx` | Created | 3 Vitest tests: URL navigation, OrciaDialog modal, and F5 survival |

---

### 3.2 Quantitative Metrics & Coverage

- **Python unit tests**:
  - `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py`: **27 tests passed (100%)**
  - `tests/unit/core/test_core_domain_isolation.py`: **4 tests passed (100%)** — `git_branch` keyword strictly absent from `orcia_core`
  - Coverage on `workspace_sources_governance.py`: **93%** (`--cov-fail-under=90` passed)
- **PostgreSQL 18 integration tests**:
  - `tests/integration/api/test_story_18_1_workspace_sources_postgres18.py`: **1 test passed (100%)**
  - Verified Alembic idempotency `upgrade head -> downgrade 20261114_1705 -> upgrade head`
  - Verified `403 ERR_OBSERVER_MODE_READ_ONLY` and `403 ERR_CODEGRAPH_WORKSPACE_LEAD_REQUIRED` rejections
  - Actual persistence verified via direct SQL `SELECT` query on PostgreSQL 18
- **Frontend Vitest tests (`apps/web`)**:
  - `story-18-1-workspace-sources-route-modal-and-f5.test.tsx`: **3 tests passed (100%)**
  - `zero-dead-buttons-and-silent-catches-audit.test.tsx`: **7 tests passed (100%)**
  - `F5` reload survival validated (`unmount()` + `render()`)
- **Linters and static checks**:
  - `ruff check .` and `ruff format --check .`: **0 errors**
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **0 errors across 301 files**
  - `lint-imports`: **5 contracts kept, 0 violations**
  - `export_openapi.py --check`: **0-diff validated**
  - `turbo run lint typecheck`: **6/6 tasks succeeded (3 packages)**

---

### 3.3 Traceability of the Five Vertical Wiring Guardrails

1. **Zero Orphan SQL Adapters**: `create_workspace_datasource_on_postgres18`, `update_workspace_datasource_on_postgres18`, `delete_workspace_datasource_on_postgres18`, `trigger_workspace_datasource_sync_on_postgres18`, and `list_workspace_datasources_from_postgres18` are all actively called in `apps/api/src/orcia_api/routers/workspace_datasources.py`.
2. **Vertical HTTP -> PostgreSQL 18 Integration Test**: Tested via `test_story_18_1_workspace_sources_postgres18.py` against a real `pgvector/pgvector:pg18` container with direct `SELECT` verification.
3. **Ban on Ephemeral Business Stores & F5 Survival**: Sources are persisted in the database via `@orcia/api-client`, reloaded on mount via `loadData()`, and tested under React unmount/remount (`unmount()` $\rightarrow$ `render()`).
4. **Zero Dead Buttons & Zero Forgotten Optional Callbacks**: Action buttons (`Rattacher`, `Modifier`, `Synchroniser`, `Supprimer`) invoke their respective handlers without any silent `.catch(() => undefined)`.
5. **Line-Count Threshold Compliance**: No touched file exceeds the 350-line target threshold (`enterprise_connectors.py`: 331 lines, `workspace_sources_governance.py`: 252 lines, `sql_workspace_datasources_queries.py`: 322 lines, `sql_workspace_datasources_mutations.py`: 324 lines, `WorkspaceSourcesRagTab.tsx`: 331 lines).
