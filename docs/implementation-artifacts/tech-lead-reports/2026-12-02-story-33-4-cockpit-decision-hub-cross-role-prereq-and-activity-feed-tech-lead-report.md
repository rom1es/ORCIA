# Tech Lead Report — Story 33.4: Cockpit Role-Personalized Decision Hub, Cross-Role Prerequisite (`blockedByProfile`), `24h / 7j` Activity Feed & FinOps Alignment

- **Story:** `33-4-cockpit-decision-hub-cross-role-prereq-and-activity-feed`
- **Epic:** `Epic 33` (`Lot 4 — Decision Hub & FinOps Alignment`)
- **ADs / Decisions:** `AD-14` (A3), `AD-22`, `D7`, `WIP-UX-12`, `WIP-UX-13`
- **CAPs:** `CAP-040`, `CAP-041`, `CAP-061`, `CAP-063`, `CAP-067`, `CAP-200`, `CAP-203`

## 1. Needs Analysis

### 1.1 Current Gaps
1. **Onboarding & Cross-Role Prerequisites (`orcia_core/bootstrap`, `bootstrap_accostage.py`, `schemas/_bootstrap_setup.py`, `ProgressiveDay0AccostageBanner.tsx`, `features/cockpit/index.tsx`):**
   - `AccostageStatusResponse` exposes `visible_milestones` filtered by role, but lacks a structured `blocked_by_profile` list when non-admin roles (`TEAM_LEAD`, `BU_LEAD`, `BU_DIRECTOR`, `CONTRIBUTOR`) depend on Platform Administrator setup (e.g., document indexing / AI models) without exposing Admin PII.
   - `CockpitFeaturePanel` currently keeps `ProgressiveDay0AccostageBanner` visible even when all role-scoped milestones are completed, and lacks per-role dismissal state.
2. **Pending Decisions & Quick Access Retirement (`CockpitOrientationCards.tsx`, `StreamlinedCockpitView.tsx`, `features/cockpit/index.tsx`):**
   - When 0 decisions are pending, `CockpitOrientationCards` renders 3 Quick Access module buttons (`cockpit-orientation-card-{assistant,processes,spaces}`) instead of the calm Decision Hub empty state (`"Aucune décision ni revue en attente — tout est à jour"` / `"No pending decisions or reviews — you're all caught up"`).
   - Pending review cards do not load from `@orcia/api-client` `listProcessPendingRuns` or deep-link directly to `/spaces/$workspaceId/reviews`.
3. **Activity Feed & Inline Run Form Retirement (`workflows.py`, `schemas/process_studio_v2.py`, `_sql_workflow_v2_pending_query.py`, `CockpitRunsSection.tsx`):**
   - `GET /api/v1/workflows/v2/runs` lacks a server-backed `window` (`24h` | `7d`) time-filter parameter.
   - `CockpitRunsSection.tsx` still renders `cockpit-launch-run-form` instead of the `"Activité récente & Exécutions"` / `"Recent activity & runs"` feed with `24h / 7j` toggle and `/spaces/$workspaceId/processes` links.
4. **FinOps Personal-Space Alignment (`features/finops/index.tsx`, `useFinopsDashboardController.ts`):**
   - `/finops` does not explicitly display the personal-space budget exclusion notice (`"Les espaces personnels (Mon espace personnel) sont exclus des budgets d'équipe et de la plateforme."` / `"Personal spaces (My Personal Space) are excluded from team and platform budgets."`) and fallback `WORKSPACE` scope selection does not prefer non-personal spaces.

## 2. Implementation Plan

### 2.1 Backend Changes
1. **`packages/orcia-core/src/orcia_core/bootstrap/`** (`_progressive_accostage_models.py`, `_bootstrap_locales.py`, `progressive_accostage.py`, `__init__.py`, `_lazy_exports.py`):
   - Add `AccostageBlockedPrerequisite` dataclass + `blocked_by_profile` tuple on `AccostageStatusReport`, populated strictly for non-admin, non-observer authenticated roles when admin-only prerequisites (`first-llm-model`, `first-datasource` / document indexing) are incomplete, with neutral bilingual labels (`"En attente d'un Administrateur de plateforme : indexation documentaire"` / `"Waiting on a Platform Administrator: document indexing"`) and zero Admin PII.
2. **`apps/api/src/orcia_api/schemas/_bootstrap_setup.py` & `schemas/bootstrap.py` & `routers/_bootstrap_llm_routes.py` & `routers/bootstrap_accostage.py`:**
   - Add `AccostageBlockedPrerequisiteItem` and `blocked_by_profile: list[AccostageBlockedPrerequisiteItem]` on `AccostageStatusResponse`, serialized cleanly with zero Admin PII.
3. **`packages/orcia-core/src/orcia_core/workflows/_internal/` & `apps/api/src/orcia_api/routers/{workflows.py,_workflows_pending_runs.py}` & `schemas/process_studio_v2.py`:**
   - Add optional `window: Literal["24h", "7d"] | None = None` query parameter on `GET /api/v1/workflows/v2/runs` and `window` echo on `ProcessPendingRunsListResponse`; filter both PG18 SQL (`COALESCE(updated_at, created_at) >= :since_dt`) and memory fallback cleanly.

### 2.2 API Client & Frontend Changes
1. **`packages/api-client/src/`**: Regenerate OpenAPI types (`packages/api-client/src/generated/`) and pass `window?: "24h" | "7d"` in `createWorkflowsV2DomainClient.listProcessPendingRuns`.
2. **`packages/ui/src/primitives/`**:
   - Update `CockpitOrientationCards.tsx` + `StreamlinedCockpitView.tsx` to retire Quick Access module buttons, display the calm empty state when 0 decisions exist, and support `workspaceId` on `CockpitPendingDecisionItem` / `FocusReviewWorkshopLeaseInfo`.
   - Update `ProgressiveDay0AccostageBanner.tsx` to support optional `blockedPrerequisites` rows (`"Copier la demande"` + zero Admin PII) and optional `onDismiss` callback.
3. **`apps/web/src/features/cockpit/` & `apps/web/src/components/platformSetup{Hydration,HydrationMappers}.ts`**:
   - Hydrate `blockedByProfile` from `AccostageStatusResponse`.
   - Hide onboarding card once role-scoped steps are complete unless `blockedByProfile` is active; support per-role dismissal persisted in browser storage.
   - Fetch pending reviews + `24h / 7j` activity runs via `@orcia/api-client` `listProcessPendingRuns`, deep-link pending reviews to `/spaces/$workspaceId/reviews`, retire `cockpit-launch-run-form` in `CockpitRunsSection.tsx`, and link activity feed runs to `/spaces/$workspaceId/processes`.
4. **`apps/web/src/features/finops/` & `apps/web/src/i18n/locales/`**:
   - Prefer non-personal workspaces for `WORKSPACE` fallback in `useFinopsDashboardController.ts` and render `finops-personal-space-exclusion-notice` in `FinopsFeaturePanel` with strict `fr`/`en` i18n parity.

### 2.3 Scoped Test Plan (`AD-17`)
- **Backend Unit (`tests/unit/`)**: Extend `tests/unit/test_story_24_5_accostage_and_inbox_help.py` (`blocked_by_profile` matrix + zero PII) and `tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py` (`window=24h|7d` SQL/memory filtering & FastAPI query param).
- **UI & Web Unit (`packages/ui/src/__tests__/`, `apps/web/src/__tests__/`)**: Update retired assertions in `four-zone-shell-and-cockpit.test.tsx`, `story-23-5-sobriety-and-login-brand.test.tsx`, `story-25-1-personal-workspace-accostage-and-processes.test.tsx`, `shell-org-and-workspaces-studio.test.tsx`, `shell-desktop-viewport-scroll-lock-audit.test.tsx`, `story-24-3-mcp-bench-packs-health-and-cockpit-wfkey.test.tsx` (zero net `[removed-assert]`), and add dedicated Story 33.4 assertions for role-scoped dismissal, `blocked_by_profile` copy request, `/spaces/$workspaceId/reviews` deep-linking, `24h / 7j` activity feed, and `/finops` exclusion notice.

## 3. Summary of Changes

### 3.1 Backend & OpenAPI Contract
- **`packages/orcia-core/src/orcia_core/bootstrap/`** (`_bootstrap_locales.py`, `_progressive_accostage_models.py`, `progressive_accostage.py`, `__init__.py`, `_lazy_exports.py`): Added `AccostageBlockedPrerequisite`, `build_blocked_by_profile_items`, and `blocked_by_profile` on `AccostageStatusReport` for non-admin, non-observer authenticated roles when admin-only prerequisites (`first-llm-model`, `first-datasource` / document indexing) are missing, with zero Admin PII.
- **`apps/api/src/orcia_api/`** (`schemas/_bootstrap_setup.py`, `schemas/bootstrap.py`, `routers/_bootstrap_llm_routes.py`): Exposed `AccostageBlockedPrerequisiteItem` and `blocked_by_profile` on `AccostageStatusResponse`.
- **`packages/orcia-core/src/orcia_core/workflows/_internal/`** (`_sql_workflow_v2_pending_query.py`, `sql_workflow_v2_runs.py`) & **`apps/api/src/orcia_api/`** (`schemas/process_studio_v2.py`, `routers/_workflows_pending_runs.py`, `routers/workflows.py`): Added server-backed `window: Literal["24h", "7d"] | None` filtering on `GET /api/v1/workflows/v2/runs` across PG18 SQL and memory fallback.
- **OpenAPI & Client (`packages/api-client/`, `apps/web/src/__tests__/setup/`)**: Regenerated `openapi.json`, `schema.ts`, and `generatedOpenApiMocks.ts`, and added `window?: "24h" | "7d"` to `createWorkflowsV2DomainClient.listProcessPendingRuns`.

### 3.2 UI Primitives, Cockpit Decision Hub & FinOps Alignment
- **`packages/ui/src/primitives/`** (`CockpitOrientationCards.tsx`, `StreamlinedCockpitView.tsx`, `ProgressiveDay0AccostageBanner.tsx`, `packages/ui/src/index.ts`): Retired Quick Access module buttons in favor of the calm Decision Hub empty state (`"Aucune décision ni revue en attente — tout est à jour"` / `"No pending decisions or reviews — you're all caught up"`), added `workspaceId` deep-link support on pending decision items, and added `blockedPrerequisites` (`"Copier la demande"`) + `onDismiss` support to `ProgressiveDay0AccostageBanner`.
- **`apps/web/src/features/cockpit/`** (`index.tsx`, `CockpitRunsSection.tsx`, `useCockpitDecisionHubData.ts`) & **`platformSetupHydrationMappers.ts`**: Hydrated `blockedByProfile`, implemented per-role onboarding dismissal and auto-hide on completion (unless `blockedByProfile` is active), wired `@orcia/api-client` `listProcessPendingRuns` for pending reviews (`/spaces/$workspaceId/reviews`) and the `24h / 7j` activity feed (`/spaces/$workspaceId/processes`), and retired `cockpit-launch-run-form`.
- **`apps/web/src/features/finops/`** (`index.tsx`, `useFinopsDashboardController.ts`) & **`apps/web/src/i18n/locales/`**: Displayed `finops-personal-space-exclusion-notice` in `fr`/`en` and preferred non-personal workspaces for `WORKSPACE` fallback selection.

### 3.3 Verification Summary
- Backend unit tests (`pytest --no-cov -q --tb=short`): `test_story_24_5_accostage_and_inbox_help.py`, `test_story_30_3_processes_live_llm_and_pending_runs.py`, `test_epic_9_story_9_2_accostage_and_first_user.py` — `31 passed`.
- Static checks: `ruff check` + `ruff format --check` + `mypy --strict` on all touched `.py` files, `lint-imports` (`5 kept, 0 broken`), `export_openapi.py --check`, `scripts/lint_tests.py` (`0` violations), and TS `typecheck` across `@orcia/api-client`, `@orcia/ui`, `@orcia/web` — all passed.
- Frontend unit tests: `@orcia/ui` (`four-zone-shell-and-cockpit.test.tsx`, `story-23-5-sobriety-and-login-brand.test.tsx` — `14 passed`), `@orcia/web` (`story-33-4-cockpit-decision-hub-and-finops.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `story-25-1`, `shell-org-and-workspaces-studio`, `shell-desktop-viewport-scroll-lock-audit`, `story-24-3`, `story-24-5`, `wave0-lot2`, `story-29-1` — `30 passed`; `story-6-2`, `shell-day0`, `direction-c` — `16 passed`).
- Post-audit Vitest & E2E selector remediation:
  - Fixed `ShellContainer.tsx` (`adminCreated = Boolean(accostageCounts?.adminCreated || platformAdmin !== null)`) so non-admin users with scrubbed admin PII do not trigger `FirstBootAdminSetupModal`.
  - Removed 5 AST hardcoded i18n violations across `useCockpitDecisionHubData.ts` (locale map lookup), `CockpitOrientationCards.tsx`, and `ProgressiveDay0AccostageBanner.tsx` (removed hardcoded fallback string literals; added explicit `noPendingDecisionsEmptyState` label to the `@orcia/ui` test fixtures in `four-zone-shell-and-cockpit.test.tsx` and `story-23-5-sobriety-and-login-brand.test.tsx`).
  - Migrated `apps/web/e2e/{01-day0-boot-and-f5-persistence,03-human-led-anchor-and-arbitration,19-orchestration-whatif-replay-and-gates}.spec.ts` away from retired `cockpit-orientation-card-processes` and `cockpit-launch-run-*` selectors to post-33.4 Cockpit selectors and API orchestration instantiation.
  - Verified: `pnpm --filter @orcia/ui test` (`43` files / `165` tests passed), `pnpm --filter @orcia/web exec vitest run` across the 5 audit/story suites (`5` files / `12` tests passed), `pnpm --filter @orcia/ui typecheck` & `pnpm --filter @orcia/web typecheck` (passed), and `.venv/bin/python scripts/lint_tests.py` (`0` strict violations).
