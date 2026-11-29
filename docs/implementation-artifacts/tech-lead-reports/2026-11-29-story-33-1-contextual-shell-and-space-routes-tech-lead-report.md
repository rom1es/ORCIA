---
date: 2026-11-29
story: "33-1-contextual-sidebar-space-routes-shims-and-new-space-modal"
domain: "contextual-shell-space-routes (ux)"
summary: "Story 33.1: Alternative A single contextual 240px/64px shell, canonical /spaces/$workspaceId/* URL truth with non-enumerable 403/404 guard, Strangler Fig redirect shims, OrciaDrawer, and 2-field CreateWorkspaceModal."
status: done
route: direct
baseline_commit: "df1ee243"
review_loop_iteration: 2
---

# 33-1 — Single Contextual `240px` Shell (Alternative A), `/spaces/$workspaceId/*` Routes, Redirect Shims & Minimal `+ Nouvel espace` Modal

- **Date**: 2026-11-29
- **Story / Sprint Key**: `33-1-contextual-sidebar-space-routes-shims-and-new-space-modal` (`epic-33`, Lot 1)
- **Capability(ies)**: `CAP-042`, `CAP-060`, `CAP-062`, `CAP-064`, `CAP-068`, `CAP-100` — classification: `ux`
- **Author / Context**: Implement `AD-14` Amendment A3 Alternative A shell on fresh `main` (`df1ee243`), replacing `localStorage` scope drift (`orcia.shell.active_scope_id.v1` / `"scope-global"`) with `/spaces/$workspaceId/*` URL truth while strictly fencing Stories `33.2a`–`33.5`.
- **Associated Commits**: `df1ee243` (baseline)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Double-Scope & `localStorage` Drift**: `ShellContainer.tsx`, `useShellContainerState.ts`, `shellScopeOptions.ts`, `shellPresets.ts`, and `ShellFederatedSearchModal.tsx` currently treat `orcia.shell.active_scope_id.v1` + `"scope-global"` (`"Tous mes espaces"`) as canonical navigation state across flat routes, while Space feature views read `useShellNavigation().activeScopeId` and fall back via `resolveEffectiveWorkspaceId` to `"scope-global"` or `PRIVATE_USER`.
2. **Non-Enumerable Backend Guard Gap**: `GET /api/v1/workspaces/{workspace_id}/packs` (`_workspace_packs_guards.py:70-76`) currently raises `403 ScopeAccessDeniedError` instead of `404 ResourceNotFoundError` for unauthorized `PRIVATE_USER` and `CONFIDENTIAL_RESTRICTED` spaces, leaking existence against `AD-14` A3 §2 and `AD-21` `hidden_when_unauthorized`.
3. **Design System & Viewport Alignment (`AD-22` / Prototype Reference)**: `packages/ui/src/styles/tokens-{palette,shell}.css` and `FourZoneDirectionCShell` use `#EAF2FB` canvas, `68px` collapsed rail, `52px` topbar, `340px` help column, and a mobile bottom tab bar instead of Alternative A (`#F8FAFC` canvas, `240px`/`64px` sidebar, `56px`/`h-14` topbar, `300px` toggleable help drawer, and a single `<768px` `260px max-w-[85vw]` slide-over `OrciaDrawer`).
4. **Minimal Creation (`D2`)**: `CreateWorkspaceCard.tsx` exposes `lifecycle_phase`, manual `Privé`, and `CONFIDENTIAL_RESTRICTED`, and `createWorkspaceViaServer` silently falls back to `orgUnits[orgUnits.length - 1]` when team selection is missing.

### 1.2 Explicit Architecture Contracts (`AD-14` A3, `AD-16`, `AD-21`, `AD-22`)
1. **Hydrated Non-Enumerable `/spaces/$workspaceId/*` Access Probe & Space Wiring**:
   - **Endpoint**: Existing read-only `ScopeAccessGuard`-protected endpoint **`GET /api/v1/workspaces/{workspace_id}/packs`** (`apps/api/src/orcia_api/routers/workspace_packs.py:51-67` -> `enforce_workspace_packs_access(..., require_write=False)` in `_workspace_packs_guards.py:39-79`, pure `SELECT` queries, zero catalog-refresh mutations), invoked via typed `@orcia/api-client` method `client.listWorkspacePacks(workspaceId)` (accepting UUID or slug because `evaluator.get_workspace(cleaned_ws)` resolves both).
   - **Non-Enumerable `404` vs `403` Fix in `_workspace_packs_guards.py:70-76`**:
     - Unauthorized `PRIVATE_USER` (`ws.ui_visibility_mode == "PRIVATE_USER"` and `personal_owner_user_id != user.id`) and unauthorized `CONFIDENTIAL_RESTRICTED` (`ws.visibility_mode == "CONFIDENTIAL_RESTRICTED"` and `access is None`) raise **`404 ResourceNotFoundError(instance=path)`** (`AD-14` A3 §2, `AD-21` §2 `hidden_when_unauthorized`).
     - Unauthorized `STANDARD` (`access is None`) continues raising **`403 ScopeAccessDeniedError(instance=path)`** (preserving Story 31.4/31.7 `STANDARD` cross-tenant `403` contracts).
     - Note: Backend pack activation (`D4`, Story `33.2a`) remains strictly untouched.
   - **Hydration Gate & Fail-Closed UI (`SpaceLayoutGuardView.tsx`)**:
     - Mounted on parent layout route `/spaces/$workspaceId` (while `/spaces` shim is a **sibling** route, not a parent).
     - Waits strictly until `!auth.isHydrating && auth.isAuthenticated && !isInitialLoading` (zero pre-hydration fetches).
     - Probe fires **only when `$workspaceId` or authenticated user changes** (`useEffect` deps `[workspaceId, authUserKey, isHydrated]`), **never** on intra-space section transitions.
     - **`403`** (`ERR_SCOPE_ACCESS_DENIED`): renders explicit bilingual Access Denied card (`data-testid="space-route-access-denied"`) with `"← Retour au Cockpit"` / `"← Back to Cockpit"` CTA (`data-testid="space-error-back-to-cockpit"`).
     - **`404`** (`ERR_RESOURCE_NOT_FOUND`): renders explicit bilingual Not Found card (`data-testid="space-route-not-found"`) with `"← Retour au Cockpit"` / `"← Back to Cockpit"` CTA.
     - **`5xx` / `401` / network error**: fail-closed RFC 9457 error panel (`data-testid="space-route-error"`) with Retry button + `"← Retour au Cockpit"`; **never** renders `<Outlet />` and **never** silently redirects.
     - **`200`**: updates ephemeral `lastVisitedWorkspaceId`, supplies live `activePacksCount` (`packs.filter(p => p.is_active).length`) to `ShellContainer` Space sidebar, clears transient draft/thread state on workspace change, and renders `<Outlet />` keyed by `$workspaceId`.
   - **Canonical 9-Route Child Mapping & URL-to-Context Wiring**:
     - `/spaces/$workspaceId` (index) -> `<Navigate>` / replace redirect to `/spaces/$workspaceId/assistant`.
     - `/spaces/$workspaceId/assistant` -> `<ModuleWorkspaceView moduleKey="inbox" inboxMode="assistant" />`
     - `/spaces/$workspaceId/processes` -> `<ProcessesHubPage />`
     - `/spaces/$workspaceId/reviews` -> `<ModuleWorkspaceView moduleKey="gates" />`
     - `/spaces/$workspaceId/deliverables` -> `<ModuleWorkspaceView moduleKey="admin" initialWorkspaceId={workspaceId} initialTab="DELIVERABLES" />`
     - `/spaces/$workspaceId/sources` -> `<ModuleWorkspaceView moduleKey="admin" initialWorkspaceId={workspaceId} initialTab="SOURCES" />`
     - `/spaces/$workspaceId/agents` -> `<ModuleWorkspaceView moduleKey="catalog" catalogMode="agents" />`
     - `/spaces/$workspaceId/glossary` -> `<ModuleWorkspaceView moduleKey="admin" initialWorkspaceId={workspaceId} initialTab="GLOSSARY" />`
     - `/spaces/$workspaceId/packs` -> `<SpacePacksRouteView workspaceId={workspaceId} />` (renders `<OrciaPageHeader>` + `<WorkspacePacksTabSection workspaceId={workspaceId} />`)
     - `/spaces/$workspaceId/settings` -> `<ModuleWorkspaceView moduleKey="admin" initialWorkspaceId={workspaceId} initialTab="MEMBERS" />`
     - **Zero `"scope-global"` / `"Tous mes espaces"` Truth**: `ShellContainer` derives `ShellNavigationContext.activeScopeId` strictly from URL `$workspaceId` when on `/spaces/$workspaceId/*` and `""` in Platform Mode (`EMPTY_DEFAULT_SCOPES` drops `"scope-global"`, `ShellNavigationContext` defaults `activeScopeId` to `""`, `useShellContainerState` drops `orcia.shell.active_scope_id.v1` canonical reads/writes, `useShellAutonomousSupervision` skips workspace-scoped calls when `activeScopeId === ""`, and `ShellFederatedSearchModal` defaults `TopHeaderSearchCommand` `initialScope` to `"WORKSPACE"` in Space Mode and emits `/spaces/$workspaceId/*` deep-links rather than `/workspaces`).
     - **Sidebar Space Badges**: `Revues` pending count = `setup.runs.filter(r => r.workspaceId === space.workspaceId && r.status === "AWAITING_HUMAN_GATE").length`; `Sources` connected count = `setup.datasources.filter(d => d.workspaceName === space.name).length`; `Packs` active count = live `activePacksCount` from `SpaceLayoutGuardView` probe (`undefined` when not yet probed for another space).
     - **Transient State Keys Cleared on Space Switch (`clearTransientSpaceState()`)**: `orcia.assistant.active_conversation_id.v1`, `orcia.assistant_active_folder_id.v1`, and `orcia.assistant_prefill_prompt.v1` (`orcia.assistant_saved_conversations.v1` is preserved across space switches and cleared only on logout/boot-epoch reset).

2. **`OrciaDrawer` Primitive API, Help Drawer & Design Tokens (`AD-22` Compliant)**:
   - **`packages/ui/src/primitives/OrciaDrawer.tsx`** encapsulates `@radix-ui/react-dialog` inside `@orcia/ui` (zero `@radix-ui/*` in `apps/web`, zero raw `#hex` outside `tokens*.css`, zero inline `<svg>` outside `components/icons/`).
   - Props: `open`, `onOpenChange`, `side: "left" | "right"`, `mode: "overlay" | "docked"`, `title`, `closeLabel`, `testId?`, `closeButtonTestId?`, `scrollContainerRef?`, `onScroll?`, `widthClassName?` (`w-[260px] max-w-[85vw]` for `overlay`; `w-[300px]` for `docked`), `style?`, `headerActions?`, `footer?`, `children`.
   - `FourZoneHelpAsideColumn` delegates directly to `OrciaDrawer` (`mode={isMobile ? "overlay" : "docked"}`, `testId="four-zone-contextual-help-column"`, `closeButtonTestId="contextual-help-close-btn"`, `scrollContainerRef={asideRef}`, `onScroll={updateScrollOverflowState}`, `style={{ overflowY: "auto" }}`, desktop width `var(--help-drawer-width, 300px)`), avoiding nested `<aside>` tags and preserving `contextual-help-scroll-indicator` and `ContextualHelpColumnAndCenter` (`contextual-help-hybrid-panel`) in both desktop and mobile overlay modes. `computeDefaultHelpColumnOpen` stays exported and unchanged for `four-zone-shell-and-cockpit.test.tsx`; `? Aide` toggles the drawer cleanly. `GuidanceDrawer` (`data-testid="guidance-drawer"`) stays intact as the inline workflow checklist primitive.
   - `<768px` Mobile Shell: when `shellMode` is active, `FourZoneDirectionCShell` renders a single `OrciaDrawer` (`mode="overlay"`, `side="left"`, `widthClassName="w-[260px] max-w-[85vw]"`, `testId="mobile-navigation-drawer"`, `overflow-x-hidden`), suppressing `MobileCompanionBottomBar` and `pb-20` bottom padding.
   - **Tokens (`tokens-palette.css`, `tokens-shell.css`)**: `--color-surface-bg: #F8FAFC`, `--color-primary-cobalt: #2563EB`, `--sidebar-expanded-width: 240px`, `--sidebar-collapsed-width: 64px`, `--topbar-height: 56px`, `--help-drawer-width: 300px`, `--dock-width: 300px`, `--mobile-drawer-width: 260px`, `--font-sans` (`Plus Jakarta Sans`). `FourZoneSidebarRail`, `FourZoneTopHeaderSection`, `FourZoneHelpAsideColumn`, and `OrciaDrawer` consume `var(--*)` CSS tokens instead of hardcoded `68px`/`52px`/`340px`.

3. **Deterministic Flat-Route Redirect Shims, `isPersonal`, `/admin?tab=` & `D2` Modal**:
   - **`isPersonal` Contract**: Add `readonly isPersonal?: boolean` to `ControlCenterWorkspaceGovItem` (`WorkspaceControlCenter.tsx`) and populate `isPersonal: Boolean(wsDto.is_personal || wsDto.visibility_mode === "PRIVATE_USER")` in `mapRemoteApiWorkspaces` (`platformSetupHydrationMappers.ts`). Helper `isPersonalSpace(ws)` checks `Boolean(ws.isPersonal || ws.visibilityMode === "PRIVATE_USER")`.
   - **Flat-Route Shim Resolution (post-hydration only)**:
     1. Ephemeral `sessionStorage` `lastVisitedWorkspaceId` (`orcia.shell.last_visited_workspace_id.v1`, cleared immediately on logout and user switch) if present in hydrated accessible `workspaces`;
     2. Else first accessible non-personal Team Space (`!isPersonalSpace(w)`);
     3. Else `PRIVATE_USER` personal space (`isPersonalSpace(w)`), else `workspaces[0]`;
     4. Else `/cockpit` when `workspaces.length === 0`.
   - **Route Shim Mapping**: `/assistant -> /spaces/$wsId/assistant`, `/inbox -> /spaces/$wsId/reviews`, `/processes -> /spaces/$wsId/processes`, `/agents -> /spaces/$wsId/agents`, `/catalog -> /spaces/$wsId/packs`, `/gates -> /spaces/$wsId/reviews`, `/workspaces` & `/spaces` -> `/spaces/$wsId/settings`, `/workspaces/$wsId -> /spaces/$wsId/settings`, `/workspaces/$wsId/sources -> /spaces/$wsId/sources`, `/settings` & `/configuration` -> `/admin` (forwarding `?tab=`, `?tab=organization -> /organization`), `/settings/packs -> /admin?tab=packs`, `/settings/ai-models -> /admin?tab=models`. Preserved unchanged: `/login`, `/profile`, `/showcase`, `/bootstrap`, `/wizards`, `/activity`, `/ontology`, `/processes/{vsm,studio,runs}/*`.
   - **`/admin?tab=` Reactivity (`settings.tsx`)**: Sync `activeTab` from reactive router `search.tab` / `initialTab` via `useEffect` when navigating from `/settings/packs` or `/settings/ai-models` to `/admin?tab=...` (leaving `settingsRbacResolver.ts` SECOPS `connectors`/403 changes strictly fenced to `33.2b`).
   - **Minimal `+ Nouvel espace` Modal (`CreateWorkspaceModal.tsx`, `D2`)**: Replaces `CreateWorkspaceCard.tsx` modal usage in `workspaces/index.tsx` and mounts globally in `ShellContainerModals`. Strictly 2 fields (`name` + `owner_org_unit_id` from `TEAM` org units). Blocks submission inline with zero API call when `teamUnits.length === 0` or unselected (showing link to `/organization`); `createWorkspaceViaServer` only accepts valid team/explicit `ownerOrgUnitId` without silently falling back to an unrelated org unit. Passes `visibilityMode: "STANDARD"`, `lifecyclePhase: "BUILD"` only, creates via `POST /api/v1/workspaces`, clears transient state, and navigates to `/spaces/$newId/assistant`.

### 1.3 Acceptance Criteria
| # | Given / When / Then Criterion |
| :--- | :--- |
| AC1 | Platform Mode renders single `240px` sidebar (`Plateforme` with `Administration` gated to `PLATFORM_ADMIN`/`SECOPS` + `Mes Espaces` with personal space pinned first, pending badges, `+` modal trigger, filter when `> 4` spaces) and topbar `ORCIA > <Screen>` (never team or workspace name). |
| AC2 | Space Mode transitions the same `240px` sidebar in-place to `← Retour Plateforme` + searchable `Space Switcher ⌄` (zero `"Tous mes espaces"` / `"scope-global"`, `+ Nouvel espace` footer) + `TRAVAIL`/`WORK` (`Assistant`, `Processus`, `Revues`, `Livrables`, `Sources`) + `CONFIGURATION` (`Agents`, `Glossaire`, `Packs`, `Paramètres`), sticky user footer (`Mon Compte` -> `/profile`), and topbar `ORCIA > [<Billing Team> if !personal] > <Space Name> > <Section>`. |
| AC3 | `[` outside editable inputs collapses `240px` -> `64px`; `⌘K` opens space-scoped search; `? Aide` toggles `300px` right-side `OrciaDrawer` preserving `four-zone-contextual-help-column` & `contextual-help-hybrid-panel`; `<768px` uses one `260px max-w-[85vw]` slide-over `OrciaDrawer` with zero horizontal overflow. |
| AC4 | Cold `F5` / direct `/spaces/$workspaceId/*` waits for auth + workspace hydration, probes `GET /api/v1/workspaces/{workspace_id}/packs` only on `$workspaceId` change, renders `404` for non-existent/unauthorized `PRIVATE_USER`/`CONFIDENTIAL_RESTRICTED` spaces and `403` for unauthorized `STANDARD` spaces (both with `← Retour au Cockpit`, fail-closed on `5xx`/`401`, never silently redirecting), and clears transient assistant draft/thread keys on space switch. |
| AC5 | Flat-route redirect shims resolve deterministically via session-only `lastVisitedWorkspaceId` (cleared on logout/user switch); `/admin?tab=` reacts cleanly; `+ Nouvel espace` (`CreateWorkspaceModal`) exposes only `name` + `owner_org_unit_id`, creates `STANDARD`, and navigates to `/spaces/$newId/assistant`; `33.2a`–`33.5` stay untouched. |

### 1.4 I/O & Edge Cases
| Input / Condition | Expected Output / Guard |
| :--- | :--- |
| Pre-hydration (`auth.isHydrating` or `isInitialLoading`) on `/spaces/$workspaceId/*` or shims | Renders loader only; zero `listWorkspacePacks` calls and zero redirects |
| Intra-space navigation (`/spaces/w1/assistant` -> `/spaces/w1/packs`) | Probe does NOT re-fire when `$workspaceId` is unchanged |
| Unauthorized `PRIVATE_USER` / `CONFIDENTIAL_RESTRICTED` vs unauthorized `STANDARD` vs `5xx` | Backend returns `404` vs `403`; UI renders `404`/`403`/error + `← Retour au Cockpit` (fail-closed) |
| Logout or user switch | `clearLastVisitedWorkspaceId()`, `clearTransientSpaceState()`, and `clearSavedActiveScopeId()` execute immediately |
| `CreateWorkspaceModal` blank name or `teamUnits.length === 0` | Inline validation error / `/organization` prompt; zero API call |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Backend Non-Enumerability Guard (`apps/api/`)
- [ ] `apps/api/src/orcia_api/routers/_workspace_packs_guards.py`: return `404 ResourceNotFoundError` for unauthorized `PRIVATE_USER` and `CONFIDENTIAL_RESTRICTED` workspaces while keeping `403 ScopeAccessDeniedError` for unauthorized `STANDARD` workspaces.

### 2.2 Design System & UI Primitives (`packages/ui/`)
- [ ] `packages/ui/src/styles/tokens-{palette,shell}.css`: `#F8FAFC`, `#2563EB`, `240px`/`64px`, `56px`, `300px` (`--dock-width`/`--help-drawer-width`), `260px`, `Plus Jakarta Sans`, `.tabular-nums`, drawer & popover utility styles.
- [ ] `packages/ui/src/primitives/OrciaDrawer.tsx` (new, `<= 220` L) + `packages/ui/src/index.ts` export.
- [ ] `packages/ui/src/primitives/{FourZoneShellTypes,ContextualSidebarPlatformMode,ContextualSidebarSpaceMode,FourZoneSidebarRail,FourZoneTopHeaderSection,FourZoneHelpAsideColumn,FourZoneDirectionCShell,FourZoneShellWorkspaceBody,WorkspaceControlCenter,TopHeaderSearchCommand,CommandPaletteModal,GuidanceDrawer}.tsx` (`<= 300` L/file).

### 2.3 Routing, Guard, Shims & Minimal Modal (`apps/web/`)
- [ ] `apps/web/src/components/{sessionLastVisitedSpace,shellPresets,shellScopeOptions,shellUnifiedScope,useShellContainerState,useShellAutonomousSupervision,shellBreadcrumbAndScope,shellBreadcrumbBuilders,ShellContainer,ShellContainerModals,ShellFederatedSearchModal,platformSetupHydrationMappers,platformSetupWorkspaces,shellNavigationContext}.ts*` (`<= 300` L/file).
- [ ] `apps/web/src/routes/{SpaceLayoutGuardView,SpacePacksRouteView,LegacyFlatRouteShims,settings}.tsx` + `apps/web/src/router.tsx` (`/admin`, `/spaces/$workspaceId/*`, sibling `/spaces` & legacy shims).
- [ ] `apps/web/src/features/workspaces/{CreateWorkspaceModal,index}.tsx` (`CreateWorkspaceModal` replaces `CreateWorkspaceCard` modal usage).
- [ ] `apps/web/src/i18n/locales/{shell_and_search_labels*,shell_space_mode_labels*}.ts` (`fr`/`en` parity, preserving `"Mon Compte"`).

### 2.4 Test Pyramid Impact Analysis (`AD-17`)
- [ ] **Layer 1a & 2 (Python)**: update `tests/unit/packs/test_story_31_4_api_helpers_cov.py` (`PRIVATE_USER`/`CONFIDENTIAL_RESTRICTED` -> `ResourceNotFoundError`, `STANDARD` -> `ScopeAccessDeniedError`, `added_assert_lines >= removed_assert_lines`) + verify `tests/unit/packs/test_pack_guard_matrix.py` + add non-enumerable `404` vs `403` PG18 assertion.
- [ ] **Layer 1b (`@orcia/ui`)**: `packages/ui/src/__tests__/story-33-1-contextual-shell-and-drawer.test.tsx`.
- [ ] **Layer 1b (`@orcia/web`)**: `apps/web/src/__tests__/story-33-1-space-route-guard-and-shims.test.tsx` + targeted updates to directly impacted shell/modal Vitest tests (`added_assert_lines >= removed_assert_lines`).
- [ ] **Layer 3 & Governance**: sequential `pnpm --filter @orcia/ui test`, `pnpm --filter @orcia/web typecheck`, `pnpm --filter @orcia/web test`, `pnpm site:sync && pnpm site:check`, `check_implementation_docs.py`, `check_agent_rules.py`, `lint_tests.py`, tooling pytests, `agent_check.py static`, `agent_check.py impact`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Delivered Files & Scope Fences
- **Backend Non-Enumerability Guard (`apps/api/`)**:
  - Updated `apps/api/src/orcia_api/routers/_workspace_packs_guards.py` (`enforce_workspace_packs_access`) to return `404 ResourceNotFoundError` for unknown, unauthorized `PRIVATE_USER`, and unauthorized `CONFIDENTIAL_RESTRICTED` spaces, while keeping `403 ScopeAccessDeniedError` for unauthorized `STANDARD` spaces.
  - Added unit coverage in `tests/unit/packs/test_story_31_4_api_helpers_cov.py` and PG18 Layer 2 integration coverage in `tests/integration/test_space_pack_guard_non_enumerable_postgres18.py` (`@pytest.mark.story("33.1")`, `create_app()`, `isolated_worker_pg18_env`, zero mocks).
- **Design Tokens, `OrciaDrawer` & Alternative A Shell (`packages/ui/`)**:
  - Updated `packages/ui/src/styles/tokens-{palette,shell}.css` (`#F8FAFC` canvas, `#2563EB` primary cobalt, `240px`/`64px` sidebar, `56px` topbar, `300px` help drawer, `260px` mobile drawer, `Plus Jakarta Sans`, `.tabular-nums`).
  - Added `packages/ui/src/primitives/OrciaDrawer.tsx`, `ContextualSidebarPlatformMode.tsx`, `ContextualSidebarSpaceMode.tsx`, `SpaceSwitcherPopover.tsx`, `FourZoneLegacySidebarNav.tsx`, `FourZoneMobileNavigationSlot.tsx`; exported `OrciaDrawer` & types from `packages/ui/src/index.ts`.
  - Refactored `FourZoneShellTypes.ts`, `FourZoneSidebarRail.tsx`, `FourZoneTopHeaderSection.tsx`, `FourZoneHelpAsideColumn.tsx`, `FourZoneDirectionCShell.tsx`, `FourZoneShellWorkspaceBody.tsx`, and `WorkspaceControlCenter.tsx` (preserving `four-zone-contextual-help-column` & `contextual-help-hybrid-panel`, `[` collapse, `⌘K`, `? Aide` `300px` drawer, `<768px` single `260px max-w-[85vw]` slide-over drawer, zero `"Tous mes espaces"` / `"scope-global"`).
  - Added UI unit suite `packages/ui/src/__tests__/story-33-1-contextual-shell-and-drawer.test.tsx`.
- **Canonical `/spaces/$workspaceId/*` Routes, Non-Enumerable Guard, Shims & Minimal Modal (`apps/web/`)**:
  - Added `apps/web/src/routes/SpaceRoutesTree.tsx`, `SpaceLayoutGuardView.tsx` (hydrated `GET /api/v1/workspaces/{workspace_id}/packs` probe firing only on `$workspaceId` change, explicit `403`/`404`/error fail-closed states with `← Retour au Cockpit`), `SpacePacksRouteView.tsx`, and `LegacyFlatRouteShims.tsx`, wired in `apps/web/src/router.tsx`.
  - Added `apps/web/src/components/sessionLastVisitedSpace.ts` (session-only `lastVisitedWorkspaceId`, cleared on logout & user switch); updated `ShellContainer.tsx`, `useShellContainerState.ts`, `useShellAutonomousSupervision.ts`, `shellBreadcrumbAndScope.ts`, `shellBreadcrumbBuilders.ts`, `shellPresets.ts`, `platformSetupHydrationMappers.ts`, `platformSetupWorkspaces.ts`, `ShellFederatedSearchModal.tsx`, `features/catalog/index.tsx`, `features/inbox/index.tsx`, `routes/settings.tsx`, `routes/SettingsPacksSection.tsx`, and `features/settings/packs/PacksRegistryPage.tsx` (`embedded` prop).
  - Created 2-field `apps/web/src/features/workspaces/CreateWorkspaceModal.tsx` (`name` + `owner_org_unit_id`, `STANDARD` only) and bilingual copy (`apps/web/src/i18n/locales/shell_space_mode_labels*.ts` + `shell_and_search_labels*.ts`).
  - Added frontend test suite `apps/web/src/__tests__/story-33-1-space-route-guard-and-shims.test.tsx` and updated directly impacted Vitest suites (`added_assert_lines >= removed_assert_lines`).
- **Scope Fence Verified**: Stories `33.2a`–`33.5` remain untouched (`settingsRbacResolver.ts`, backend `D4` soft activation, Space secondary views cleanup, Agents/Processes filtering, Mon Assistant canvas/folders, Cockpit Decision Hub, and flat-route shim retirement). Every newly created file and modified production file (excluding pre-existing barrel `packages/ui/src/index.ts`) is `<= 300` lines.

### 3.2 Verification Evidence (Post-Final-Edit Sequential Runs)
| Gate | Scope / Command | Observed Result |
| :--- | :--- | :--- |
| `@orcia/ui` Vitest | `pnpm --filter @orcia/ui test` | Passed: `42 files, 162 tests` |
| `@orcia/web` TypeScript | `pnpm --filter @orcia/web typecheck` | Passed: `0` errors |
| `@orcia/web` Vitest | `pnpm --filter @orcia/web test` | Passed: `109 files, 389 tests` |
| Backend packs unit | `.venv/bin/pytest -q --no-cov tests/unit/packs/` | Passed: `130` tests (`exit 0`) |
| Backend PG18 non-enum | `.venv/bin/pytest -q --no-cov tests/integration/test_space_pack_guard_non_enumerable_postgres18.py` | Passed: `1` test against live PG18 (`--no-cov`) |
| Documentation & Site | `pnpm site:sync && pnpm site:check` | Passed: `269 reports, 36 routes, 137 UI primitives` in sync (`capabilities.yaml`: `66/66` live, `63/63` E2E, `20/20` UJ) |
| Rules & Docs checks | `check_implementation_docs.py`, `check_agent_rules.py`, `lint_tests.py` | Passed: `269` reports OK, `AGENTS.md=3927 B`, `0` strict `lint_tests` violations |
| Tooling hygiene | `.venv/bin/pytest -q --no-cov tests/unit/tooling/test_generate_capabilities_index.py tests/unit/tooling/test_confidentiality_scrub_hygiene.py` | Passed: `7` tests (`exit 0`) |
| Static & Impact | `agent_check.py static`, `agent_check.py impact` | Passed: `PASS [static]: 15 gates in 57.88s` + `PASS [impact]: 170 py + 2 vitest pkg(s) in 181.60s` |

### 3.3 Deviations & Deferred Follow-Ups
- `SettingsPacksSection.tsx` embeds `<PacksRegistryPage embedded />` (rendering an inline toolbar without a duplicate `<OrciaPageHeader>` / `<h1>`) so legacy `/settings/packs` -> `/admin?tab=packs` preserves `packs-registry-v2-page` and `refresh-pack-connectors-health-btn` while keeping a single `<h1>` per page (`page-header-structure-and-visual-grammar-audit`).
- `33.2a`–`33.5` items (per-tab `SECOPS` `/admin` RBAC in `settingsRbacResolver.ts`, `D4` soft pack activation, Space secondary view cleanup, `Agents`/`Processes` filtering, `Mon Assistant` canvas, `Cockpit` Decision Hub, shim retirement) remain intentionally deferred to their scheduled stories.

### 3.4 Agent Token & Context Efficiency Report

```text
ORCIA_TRANSCRIPTS_DIR=/home/romain/.gemini/antigravity/brain .venv/bin/python scripts/agent_token_report.py --conv 7b681a68-2bc3-406e-9cc8-5178efff8eba --format markdown
```

#### Token Telemetry Report
- Conversations: `1`, Turns: `572`
- Billed Input: `149,668,745` (fresh `6,777,326`, cached `142,891,419`, avg/turn `261,659`)
- Output: `587,044`
- Duplicate `read_file`: `40.6%` (`192/473`), `generated/`: `0`

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 55 | 15,186,701 |
| `other_tool` | 38 | 9,678,463 |
| `poll_task` | 1 | 36,012 |
| `read_src` | 114 | 25,196,654 |
| `read_test` | 112 | 29,431,346 |
| `run_test_or_check` | 67 | 19,964,276 |
| `shell_explore` | 109 | 29,026,880 |
| `write_src` | 30 | 7,686,592 |
| `write_test` | 46 | 13,461,821 |

### 3.5 Architect Reviews (`bmad-architect-worker`, `pro`)
1. **Pre-Implementation Gate (`d5a0fbc2-9c82-43e4-bb45-aa57d0300da7`)**: `VERDICT: APPROVED` — validated `§1–§2` against `AD-14` Amendment A3, `AD-16`, `AD-21`, and `AD-22` prior to code edits.
2. **Post-Implementation Diff Review (`048637ef-4af5-4dde-ba38-1721b7209618`)**:
   - **Pass 1**: `VERDICT: CHANGES_REQUESTED` — flagged 2 blocking findings (`useShellAutonomousSupervision.ts` + `ShellContainer.tsx` blind UUID fallback / unhydrated SSE & runs fetches on unauthorized/unknown `/spaces/$workspaceId/*`; `platformSetupWorkspaces.ts` `orgUnits[orgUnits.length - 1]` implicit non-team fallback) plus 4 non-blocking improvements (`SpaceLayoutGuardView.tsx` canonical `workspace_id` packs key, `settings.tsx` `initialTab` sync, `ShellFederatedSearchModal.tsx` `--color-modal-backdrop`, `ShellContainer.tsx` `"scope-global"` guard).
   - **Pass 2**: `VERDICT: APPROVED` (`Non-blocking observations: none.`) after fixing both blockers, applying all 4 improvements, and verifying unit + live PG18 Layer 2 tests.
