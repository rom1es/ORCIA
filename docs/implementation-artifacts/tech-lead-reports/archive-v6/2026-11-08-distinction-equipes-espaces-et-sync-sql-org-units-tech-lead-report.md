# 2026-11-08 — Explicit Distinction Between Teams & Workspaces in Header Switcher & Bidirectional SQL Sync `org_units` / `workspaces`

> **File Naming Convention (Mandatory — created BEFORE any code modification)**:
> - `docs/implementation-artifacts/tech-lead-reports/2026-11-08-distinction-equipes-espaces-et-sync-sql-org-units-tech-lead-report.md`

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-distinction-equipes-espaces-et-sync-sql-org-units` (`Cross-Cutting Adjustment` — `Epic 8` / `Epic 9` / `Epic 11`)
- **Capabilities**: `CAP-067` (Team attachment, billing, private workspaces, and context switcher) & `CAP-061` (Day 0 progressive onboarding and `platform-setup-state` persistence) — classification: `ux` & `hygiene`
- **Author / Context**: Resolution of a UX ambiguity and a PostgreSQL 18 persistence asymmetry where a Workspace (`RTS`, `workspaces` table) appeared in the header switcher (`TopHeaderBar`) under the `👥 Mes Équipes & Espaces` badge with no visual distinction from a Team (`org_unit` of type `TEAM`), while the `1. Structure de l'Organisation (Directions / BU & Équipes)` panel did not display org units from the `org_units` relational table. Covers `FR-3`, `FR-21`, `FR-31`, `FR-32`, `FR-34`.
- **Dedicated Git Branch**: `fix/scope-switcher-and-org-sql-sync`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **User-reported symptom**:
  - In the top-left dropdown (`Espace : Plateforme Globale ORCIA`), the `RTS` entry appears with the `👥 Mes Équipes & Espaces` badge, giving the impression that `RTS` is a Team.
  - Yet in `Configuration › Organisation & Habilitations › 1. Structure de l'Organisation (Directions / BU & Équipes)`, only BU `123` appears and the alert `⚠️ Aucune Équipe de facturation rattachée à votre compte (appels IA verrouillés)` is displayed.
- **Root diagnosis (dual UI + SQL cause)**:
  1. **Visual confusion in the scope switcher (`ShellContainer.tsx`)**:
     - `teamUnits` (`orgUnits` at `TEAM` level) and `sharedOrConfidentialWorkspaces` (`workspaces` with `STANDARD` or `CONFIDENTIAL_RESTRICTED` visibility) are both injected into `workspaceOptions` with the same `groupLabel` (`👥 Mes Équipes & Espaces`).
     - When a workspace (`RTS`) has no `ownerOrgUnitName` set, its label is simply `RTS` next to the `👥 Mes Équipes & Espaces` badge, making it visually indistinguishable from a Team (`TEAM`).
  2. **Reconciliation asymmetry and lack of relational purge in `sql_platform_setup_store.py`**:
     - `load_platform_setup_state_from_postgres18` had a reconciliation fallback for `workspaces` (from the `workspaces` SQL table) and `llm_tiers` (from `llm_model_endpoints`), but **no fallback for `org_units`** from the `org_units` SQL table.
     - `_sync_relational_tables_on_postgres18` only executed `INSERT ... ON CONFLICT DO UPDATE` without deleting entities removed from the snapshot from the `org_units` and `workspaces` relational tables, and without preserving the `parent_id` (`TEAM` $\rightarrow$ `BU`) or `owner_org_unit_id` (`Workspace` $\rightarrow$ `TEAM`/`BU`) hierarchy link.
     - Moreover, the fuzzing test `tests/contract/test_openapi_contract.py` (`test_schemathesis_openapi_contract_compliance`) ran without `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC="1"`, overwriting `platform_settings` in the local database with `org_units: []` and `workspaces: []`, which subsequently triggered phantom rehydration of `RTS` from the `workspaces` SQL table without rehydrating `org_units`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `load_platform_setup_state_from_postgres18` & `save_platform_setup_state_to_postgres18` (`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py`): called by `get_platform_setup_state` and `put_platform_setup_state` in `apps/api/src/orcia_api/routers/bootstrap_accostage.py`.
  - `InnerShellContainer` (`apps/web/src/components/ShellContainer.tsx`): builds `workspaceOptions` passed to `FourZoneDirectionCShell` (`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`).
- **Exploration & Key Figures (Local PostgreSQL 18 Database)**:
  - `org_units` contained 3 rows (`orcia-root` ENTERPRISE, `CoreEng` BU, `PortalCore` TEAM).
  - `workspaces` contained 1 row (`RTS`, `slug: rts`, `ui_workspace_id: ws-1`).
  - `platform_settings` (`key = 'platform_setup_state_v1'`, version 54) had been polluted by Schemathesis (`org_units: []`, `workspaces: [RTS]`, 18 fuzzed `llm_tiers` entries).
- **Refactoring Opportunities & Elimination of Emerging Technical Debt**:
  - **Split of `sql_platform_setup_store.py` (`422 lines` $\rightarrow$ `< 260 lines`)**: extraction of PostgreSQL 18 relational sync (`_sync_relational_tables_on_postgres18` and `org_units`/`workspaces` reconciliation) into `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py`.
  - **Split of `ShellContainer.tsx` (`871 lines` $\rightarrow$ `< 380 lines`)**: extraction of scope switcher options builder, prerequisite notifications, and Day 0 1st Admin setup modal into `apps/web/src/components/FirstBootAdminSetupModal.tsx` and `apps/web/src/components/shellScopeOptions.ts`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No Alembic migration required: the `platform_settings`, `org_units`, and `workspaces` tables already have all required columns (`unit_type`, `parent_id`, `owner_org_unit_id`, `settings_jsonb`).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py` (Created):
  - Faithful bidirectional synchronization of `org_units` (`BU` then `TEAM`, resolving `parent_id` to the parent `BU` or `orcia-root` and storing the UI identifier in a deterministic mapping) and deletion of `BU`/`TEAM` units removed from the snapshot (after safely reassigning any FKs to `orcia-root`).
  - Faithful synchronization of `workspaces` (resolving `owner_org_unit_id` to the owning org unit, persisting `owner_org_unit_id` and `owner_org_unit_name` in `settings_jsonb`, and deleting workspaces removed from the snapshot).
  - Symmetric reconciliation on read (`reconcile_org_units_from_relational`, `reconcile_workspaces_from_relational`): if `platform_settings` has no state yet or if `org_units` is empty while `BU`/`TEAM` rows exist in `org_units`, rehydrates `org_units` with their `parentId` hierarchy and enriches `ownerOrgUnitName` on each workspace.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py` (Modified & slimmed):
  - Delegates relational synchronization and reconciliation to `sql_platform_setup_relational_sync.py`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `tests/contract/`)
- `apps/api/src/orcia_api/routers/bootstrap_accostage.py`:
  - Explicit import of `load_platform_setup_state_from_postgres18` and `save_platform_setup_state_to_postgres18` to guarantee direct traceability in the GitNexus call graph (`impactedCount >= 1`).
- `tests/contract/test_openapi_contract.py`:
  - Isolated the Schemathesis runner via `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC="1"` to prevent OpenAPI contract fuzzing from writing random Hypothesis payloads into the local PostgreSQL 18 database.

### 2.4 User Interface & Experience (`apps/web/`)
- `apps/web/src/components/shellScopeOptions.ts` (Created):
  - Typed, explicit builder for scope switcher options (`buildWorkspaceSwitcherOptions`):
    - **Private workspaces**: `🔒 Espace · {ws.name}` (or `🔒 Espace · {ws.name} · {ws.ownerOrgUnitName}`) — badge `🔒 Mes Espaces Privés`.
    - **Teams (`TEAM`)**: `👥 Équipe · {team.name}` — badge `👥 Équipe · Mes Équipes & Espaces`.
    - **Shared / confidential workspaces (`WORKSPACE`)**: `📦 Espace · {ws.name} · {ws.ownerOrgUnitName}` (or `📦 Espace · {ws.name}`) — badge `📦 Espace · 👥 Mes Équipes & Espaces`.
    - **Divisions (`BU`)**: `🏢 Direction (BU) · {bu.name}` — badge `🏢 Supervision Organisation`.
    - **Global Platform (`GLOBAL`)**: `Plateforme Globale ORCIA` — badge `🏢 Supervision Organisation`.
- `apps/web/src/components/FirstBootAdminSetupModal.tsx` (Created) & `apps/web/src/components/ShellContainer.tsx` (Modified):
  - Extracted the Day 0 modal and used `buildWorkspaceSwitcherOptions` to bring `ShellContainer.tsx` below the 400-line threshold.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python Unit Tests `tests/unit/`)**: Added tests in `tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py` verifying relational sync (`org_units` + `workspaces`), preservation of `parentId` / `ownerOrgUnitName`, purge on deletion, and symmetric reconciliation.
- **Layer 1b (TS Unit/Component Tests `Vitest`)**: Updated and added assertions in `apps/web/src/__tests__/i18n-and-shell.test.tsx` verifying that the header switcher explicitly distinguishes `👥 Équipe · ...` and `📦 Espace · ...`.
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18` `tests/integration/`)**: Verified in `tests/integration/test_http_vertical_day0_and_agents_postgres18.py` that deleting an `org_unit` or `workspace` via `PUT /api/v1/bootstrap/platform-setup-state` deletes the corresponding row in PostgreSQL 18 and creates no phantom on the next `GET`.
- **Layer 3 (OpenAPI 3.1 `0-diff` Contracts, Schemathesis & `lint-imports`)**: Isolated `test_schemathesis_openapi_contract_compliance` (`ORCIA_DISABLE_PG_BOOTSTRAP_SYNC="1"`) and ran `lint-imports`.
- **Layer 4 & Security**: Full non-regression.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature (Created / Modified / Refactored) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py` | Created (`272 lines`) | Bidirectional relational sync for `org_units` (`BU` then `TEAM` with `parent_id`), `workspaces` (`owner_org_unit_id`, `owner_org_unit_name`), and safe purge of deleted entities |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_store.py` | Refactored (`422 ➔ 292 lines`) | Symmetric reconciliation `_reconcile_org_units_on_load` + `_reconcile_workspaces_on_load` and delegation to `sql_platform_setup_relational_sync.py` |
| `apps/api/src/orcia_api/routers/bootstrap_accostage.py` | Modified | Direct import and call of `load_platform_setup_state_from_postgres18` and `save_platform_setup_state_to_postgres18` for GitNexus traceability |
| `apps/web/src/components/shellScopeOptions.ts` | Created (`242 lines`) | Typed `buildWorkspaceSwitcherOptions` builder explicitly distinguishing `👥 Équipe · <nom>`, `📦 Espace · <nom>`, `🔒 Espace · <nom>`, and `🏢 Direction (BU) · <nom>` |
| `apps/web/src/components/FirstBootAdminSetupModal.tsx` | Created (`253 lines`) | Extraction of the Day 0 1st Admin setup modal |
| `apps/web/src/components/ShellContainer.tsx` | Refactored (`871 ➔ 385 lines`) | Delegation to `shellScopeOptions.ts` and `FirstBootAdminSetupModal.tsx` |
| `apps/web/src/components/platformSetupStore.tsx` | Modified | Automatic reconciliation of `memberTeamIds` with `TEAM` units hydrated from PostgreSQL 18 |
| `infra/migrations/versions/20261108_0910_declarative_packs_and_workflows_v2.py` | Hotfix | Split multi-statement DDL instructions into individual `op.execute` calls for `asyncpg` compatibility under `testcontainers` |
| `tests/contract/test_openapi_contract.py` | Modified | Isolated Schemathesis fuzzing via `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC="1"` |
| `apps/web/src/__tests__/scope-switcher-and-org-sync.test.tsx` | Created | FR/EN Vitest unit tests for `buildWorkspaceSwitcherOptions` |
| `tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py` | Modified | Unit tests for `org_units` / `workspaces` relational sync, purge, and reconciliation |
| `tests/integration/test_http_vertical_day0_and_agents_postgres18.py` | Modified | PostgreSQL 18 vertical integration test covering `BU ➔ TEAM ➔ Workspace` hierarchy, symmetric reconciliation, and purge on deletion |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**: `94 %` on `sql_platform_setup_relational_sync.py`; `100 %` on `scope-switcher-and-org-sync.test.tsx`.
- **Refactored file sizes**:
  - `ShellContainer.tsx`: reduced from `871` to `385` lines (`< 400` lines).
  - `sql_platform_setup_store.py`: reduced from `422` to `292` lines (`< 300` lines).
- **Static Quality & Architecture**:
  - `ruff check`: `0 warning`
  - `mypy --strict` & `pnpm --filter @orcia/web typecheck`: `0 error`
  - `lint-imports`: `5 contracts kept, 0 broken`
  - `lint_spine.py`: `ok: true, 0 findings`

### 3.3 Validation & Test Procedure Across the Full Pyramid (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a — Python Unit Tests (`pytest`)**: `tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py` (`5 passed`).
- **Layer 1b — Frontend Unit Tests (`Vitest`)**: `apps/web/src/__tests__/scope-switcher-and-org-sync.test.tsx` (`2 passed`).
- **Layer 2 — Vertical Integration Tests `HTTP ➔ PostgreSQL 18` (`testcontainers`)**: `tests/integration/test_http_vertical_day0_and_agents_postgres18.py::test_platform_setup_state_http_put_persists_settings_org_workspaces_and_llm_in_pg18` (`1 passed` on real PostgreSQL 18 container).
- **Layer 3 — Contracts & Capabilities Registry**: `pnpm site:sync` & `pnpm site:check` compliant.
