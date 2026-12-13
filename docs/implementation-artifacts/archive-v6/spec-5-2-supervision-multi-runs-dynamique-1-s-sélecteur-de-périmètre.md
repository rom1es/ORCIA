# Technical Specification — Story 5.2 (`5-2-supervision-multi-runs-dynamique-1-s-sélecteur-de-périmètre`)

## 1. Scope & Covered Requirements
- **User Story**: `5-2-supervision-multi-runs-dynamique-1-s-sélecteur-de-périmètre`
- **Functional & Architectural Requirements**: `FR-1`, `FR-3`, `AD-4`, `AD-14`, `AD-19`, `UX-DR2`, `UX-DR11`, `UX-DR13`, `NFR-PERF-1`.
- **Delivered Components**:
  1. **Multi-Level Supervision Service & `RunAccessGuard` (`packages/orcia-core/src/orcia_core/orchestration/control_center.py`)**:
     - Recursive hierarchical consolidation (`GLOBAL -> BU -> TEAM -> WORKSPACE`) with zero `N+1` queries for the **4 fractal tabs** of the Unified Control Center:
       - **Tab 1 (`RUNS_AND_ARTIFACTS`)**: *Workflow Run* instances split into `CONTRIBUTOR_ACTION_REQUIRED` (required actions at the top) vs `READ_ONLY_OBSERVER` (observation at the bottom), `COACHING` vs `FAST_PATH` mode, `Claim` presence lock, consumed USD budget, and masking of business payloads on `CONFIDENTIAL_RESTRICTED` Workspaces for a `PLATFORM_ADMIN` who is not an explicit member (while preserving technical/FinOps supervision).
       - **Tab 2 (`DATASOURCES`)**: dedicated and shared sources (`workspace_datasources`), indexing status in the Tripartite Graph, `[STALE_WARNING]` alerts, and the 5 methodological steps of `<GuidanceDrawer />`.
       - **Tab 3 (`WORKFLOWS_AND_OVERRIDES`)**: active workflows/agents with DAG graph, 4-layer declarative override inspector (`1. Base -> 2. TEAM -> 3. WORKSPACE -> 4. USER`), and `ARCHITECTURE-SPINE.md` contract.
       - **Tab 4 (`TEAMS_AND_GOVERNANCE`)**: `org_units` tree, products/workspaces qualified by lifecycle phase **`RUN | BUILD | MIGRATION`** (`<ProductLifecycleCard />` + tailored suggested workflows), invited members, Gate delegations, and visibility policy (`STANDARD` vs `CONFIDENTIAL_RESTRICTED`).
     - **`RunAccessGuard`**: $O(1)$ verification of access mode (`CONTRIBUTOR_ACTION_REQUIRED` vs `READ_ONLY_OBSERVER`) and lock `lock:step:{step_execution_id}`, raising `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` or `HTTP 409 ERR_STEP_ALREADY_CLAIMED_BY_PEER` on any unauthorized mutation attempt.
  2. **FastAPI Endpoints (`apps/api/src/orcia_api/routers/control_center.py` & `schemas/control_center.py`)**:
     - `GET /api/v1/control-center/overview?scope_type=GLOBAL|BU|TEAM|WORKSPACE&scope_id={id}`
     - `POST /api/v1/control-center/runs/{run_id}/steps/{step_id}/mutate-check` (explicit, reusable `RunAccessGuard` check on all step/artifact/Gate mutations)
     - `PATCH /api/v1/control-center/workspaces/{workspace_id}/lifecycle` (`RUN | BUILD | MIGRATION` toggle protected by `RunAccessGuard`)
     - `GET /api/v1/control-center/command-palette?q={query}` (`< 1 s` search across Runs, Workspaces, Catalog, Ontology, and `⌘K` keyboard shortcuts)
  3. **`@orcia/ui` Design System (`packages/ui/src/primitives/`) & `apps/web` Routes**:
     - `<ProductLifecycleCard />` (`RUN | BUILD | MIGRATION` with recommended workflows)
     - `<GuidanceDrawer />` (collapsible 5-step numbered methodological drawer on Tab 2)
     - `<CommandPaletteModal />` (`⌘K` / `Ctrl+K`, `< 1 s` Run switching, shortcuts `g c`, `g i`, `g f`, `g o`, `g g`, `g a`, `g s`, `g w`, `[`, `]`, `Alt + ↑/↓`)
     - `<WorkspaceControlCenter />` (4 fractal tabs + `⌘W` scope switcher + `👁️ Read-Only Observer Mode` banner) wired to `/workspaces` and `/workspaces/$workspaceId`.
