# Story 5.2 — Dynamic Multi-Run Supervision (< 1 s), Hierarchical Scope Selector (⌘W), Multi-Level Unified Workspace Control Center (4-Tab /workspaces), RunAccessGuard (HTTP 403) & ⌘K Command Palette

- **Date**: `2026-10-30`
- **Story / Sprint Key**: `5-2-supervision-multi-runs-dynamique-1-s-sélecteur-de-périmètre` (`Epic 5`)
- **Author / Context**: Hierarchical consolidation (`GLOBAL | BU | TEAM | WORKSPACE`) of the 4 fractal tabs of the Unified Control Center (`/workspaces`), `CONTRIBUTOR_ACTION_REQUIRED` vs `READ_ONLY_OBSERVER` distinction, masking of `CONFIDENTIAL_RESTRICTED` business payloads for `PLATFORM_ADMIN` while preserving FinOps visibility, `RunAccessGuard` ($O(1)$ `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` / `HTTP 409 ERR_STEP_ALREADY_CLAIMED_BY_PEER`), `<ProductLifecycleCard />` (`RUN | BUILD | MIGRATION`), `<GuidanceDrawer />` (5 steps), and `<CommandPaletteModal />` (`⌘K` `< 1 s`) (`FR-1`, `FR-3`, `AD-4`, `AD-14`, `AD-19`, `UX-DR2`, `UX-DR11`, `UX-DR13`, `NFR-PERF-1`).
- **Associated Commits**: `working-tree`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- A BU director, platform administrator, or multi-project Tech Lead must be able to supervise multiple *Workflow Runs* and *Workspaces* simultaneously across different scopes (`GLOBAL -> BU -> TEAM -> WORKSPACE`) without ever accidentally mutating a step in `READ_ONLY_OBSERVER` mode or exposing business payloads from `CONFIDENTIAL_RESTRICTED` spaces.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`)**:
  - `MatrixPermissionEvaluator` (`risk: MEDIUM`, 15 dependents): direct reuse without breaking changes in `ControlCenterOverviewService`.
  - `WorkspaceTopologyPanel`: enrichment of `WorkspacesFeaturePanel` with `<WorkspaceControlCenter />` and `<CommandPaletteModal />`.
- **Volume Control**:
  - Split into 2 files `< 330` lines in `packages/orcia-core/src/orcia_core/orchestration/`: `control_center_models.py` (`177` lines) and `control_center.py` (`324` lines).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- Builds on `org_units`, `workspaces`, `workspace_datasources`, `workflow_runs`, `step_executions`, and `task_notifications` (`0021_story_5_1`).

### 2.2 Hexagonal Business Core (`packages/orcia-core/src/orcia_core/orchestration/control_center.py`)
- `ControlCenterOverviewService.build_overview()`: single-pass consolidation of the 4 fractal tabs (`contributor_runs`, `observer_runs`, `datasources`, `guidance_steps`, `workflow_overrides`, `org_units`, `workspaces_governance`).
- `ControlCenterOverviewService.enforce_run_mutation_guard()`: $O(1)$ guard rejecting `READ_ONLY_OBSERVER` (`403`) and locks held by a peer (`409`).
- `ControlCenterOverviewService.set_workspace_lifecycle_phase()`: `RUN | BUILD | MIGRATION` qualification with dynamic adaptation of recommended workflows.

### 2.3 API Backend Layer (`apps/api/src/orcia_api/routers/control_center.py`)
- `GET /api/v1/control-center/overview`
- `PATCH /api/v1/control-center/workspaces/{workspace_id}/lifecycle`
- `POST /api/v1/control-center/runs/{run_id}/steps/{step_id}/mutate-check`
- `GET /api/v1/control-center/command-palette`

### 2.4 Direction C User Interface (`packages/ui/` & `apps/web/`)
- `<WorkspaceControlCenter />`, `<ProductLifecycleCard />`, `<GuidanceDrawer />`, `<CommandPaletteModal />` in `@orcia/ui`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/control_center_models.py` | Created | Immutable models for the 4 fractal tabs and the `⌘K` palette |
| `packages/orcia-core/src/orcia_core/orchestration/control_center.py` | Created | `ControlCenterOverviewService` and `RunAccessGuard` |
| `apps/api/src/orcia_api/routers/control_center.py` | Created | REST routes `/api/v1/control-center/*` |
| `packages/ui/src/primitives/WorkspaceControlCenter.tsx` | Created | 4-tab control center + `⌘W` selector |
| `packages/ui/src/primitives/ProductLifecycleCard.tsx` | Created | `RUN | BUILD | MIGRATION` lifecycle card |
| `packages/ui/src/primitives/GuidanceDrawer.tsx` | Created | 5-step methodology drawer |
| `packages/ui/src/primitives/CommandPaletteModal.tsx` | Created | Universal `⌘K` palette |
| `tests/unit/test_story_5_2_control_center_and_run_access_guard.py` | Created | Story 5.2 unit and HTTP tests |

### 3.2 Quantitative Results, Metrics & Quality
- **Measured `⌘K` search**: `< 1 ms` (target `< 1 s` `NFR-PERF-1`).
- **`test_story_5_2_control_center_and_run_access_guard.py` tests**: `3 passed`.
