# Story 25.2 — 9-Entry Shell (`Mon Organisation` & 5-Tab `Administration`), `[O] ORCIA › Screen` TopBar, Single Space Selector & Removal of `ⓘ` / `Active context`

- **Date:** 2026-11-20
- **Story / Sprint Key:** `25-2-coquille-9-entrees-mon-organisation-administration-topbar-orcia-et-selecteur-espace` (`Epic 25`)
- **Capability(ies):** `CAP-058`, `CAP-060`, `CAP-064`, `CAP-067`, `CAP-203` — classification: `feature` / `ux`
- **Author / Context:** Implementation of the structural overhaul of the 4-Zone Direction C Shell (`DESIGN.md`, `EXPERIENCE.md`): expanding the sidebar menu to **9 fixed entries** (`Mon Organisation` visible to 100% of authenticated users in read-only mode outside delegation, renaming `Configuration` to `Administration` with strictly 5 tabs), placing the clickable logo **`[O] ORCIA › <Screen>`** at the very top-left of `TopHeaderBar` (without duplicating it in the Sidebar), unifying the double selector into **a single grouped `Active space` selector** (`Personnel` + `Équipe / BU` + `Tous mes espaces`) persisted and wired across all screens, and removing floating `ⓘ` header icons as well as the `Active context` / `Contexte actif` badge.
- **Associated Commits:** `(in progress — pre-implementation)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Observed Behavior:**
  1. The left Sidebar currently contains **8 entries** (`Cockpit`, `Mon Assistant`, `Mes Processus`, `Mes Agents`, `Mes Espaces`, `FinOps`, `Configuration`, `Aide`), hiding `/organization` behind the 6th button in the `/settings` tab bar and restricting `organization` to `PLATFORM_ADMIN`, `BU_LEAD`, and `TEAM_LEAD` only. Standard collaborators (`CONTRIBUTOR`, `OBSERVER`, `ONTOLOGY_LEAD`, `SECOPS`) cannot view their company's org chart via `GET /api/v1/org-units` or the Sidebar.
  2. The `Configuration` entry still carries an obsolete label compared to the target nomenclature **`Administration`** (strictly `5` tabs: `Comptes & Habilitations`, `Authentification`, `Modèles IA`, `Connecteurs`, `Packs Métiers`).
  3. **Bug 8:** The `[O] ORCIA` logo is duplicated in `FourZoneSidebarRail` above the collapse button, while `TopHeaderBar` lacks a clickable `[O] ORCIA` trigger at the very top-left followed immediately by `› <Screen>` navigating back to `/cockpit`.
  4. **Bug 7:** The Sidebar stacks two `<select>` elements (`sidebar-team-bu-selector` + `sidebar-workspace-selector`) without persistence across `F5` reload, and several business screens (`Mon Assistant`, `Mes Agents`, `Mes Processus`, `FinOps`, `Mes Espaces`) still hardcode `workspaces[0]` or remain stuck on `"GLOBAL"` instead of following the selected space. Moreover, hardcoded occurrences of `"Plateforme Globale ORCIA"` remain in `platformSetupWorkspaces.ts` and `shellPresets.ts`.
  5. **Bug 5:** The `cockpit-active-scope-badge` (`Active context: ...` / `Contexte actif : ...`) clutters `Cockpit`, and numerous floating `ⓘ` icons (`<ContextualInfoTriggerButton />`) pollute main screen card headers even though `? Aide` in `TopHeaderBar` is the single entry point for Zone 4.
- **Expected Behavior:**
  - Sidebar with **9 fixed entries** (`cockpit`, `assistant`, `processes`, `agents`, `spaces`, `organization`, `finops`, `configuration` labeled `Administration`, `help`), without vertical overflow at `1440×900`.
  - `GET /api/v1/org-units` accessible to 100% of authenticated users (with `can_* = False` outside delegation and strict preservation of `403` rejections on any unauthorized mutation), and `/organization` displaying the tree in read-only mode with `organization-readonly-access-banner`.
  - `TopHeaderBar` displaying `[O] ORCIA › <Screen>` at the very top-left (`data-testid="topbar-orcia-home-link"`), with no logo in `FourZoneSidebarRail`.
  - Single `sidebar-workspace-selector` grouped by `<optgroup>` (`Personnel` + `<Équipe / BU>` + `Tous mes espaces`), persisted in `localStorage` and cleanly reset after `pnpm db:reset`, wired via `resolveEffectiveWorkspaceId` across all screens.
  - Removal of `cockpit-active-scope-badge` and `<ContextualInfoTriggerButton />` from main screen card headers.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`npx gitnexus analyze`, `gitnexus_query`, `gitnexus_cypher`, exhaustive caller `grep`):**
  - GitNexus index refreshed on current branch (`41,667` nodes, `218,937` edges, `714` clusters, `1,487` flows).
  - Identified direct callers:
    - `FourZoneSidebarRail` (`packages/ui/src/primitives/FourZoneSidebarRail.tsx`): instantiated only by `FourZoneDirectionCShell.tsx` (and covered by `story-23-5-sobriety-and-login-brand.test.tsx`, `story-17-1-wireframe-icons-and-shell-rail.test.tsx`).
    - `FourZoneTopHeaderSection` (`packages/ui/src/primitives/FourZoneTopHeaderSection.tsx`): instantiated only by `FourZoneDirectionCShell.tsx`.
    - `buildDoubleScopeSelectorState` (`apps/web/src/components/shellScopeOptions.ts`): called only by `shellBreadcrumbAndScope.ts`.
    - `canAccessMyOrganization` (`apps/web/src/stores/settingsRbacResolver.ts`): re-exported by `authSessionStore.ts`, called by `routes/organization.tsx` and `platformSetupAccostage.ts` (+ `story-20-3` test).
    - `list_org_units` / `filter_and_annotate_org_units` (`apps/api/src/orcia_api/routers/org_units.py` & `_org_units_delegation_helpers.py`): read filter in `_org_units_delegation_helpers.py:L176-181`, mutation guards intact in `org_delegation.py` and `_finops_auth_guards.py` (which continues using `compute_managed_org_scope` for `/activity` and FinOps isolation).
- **Refactoring Opportunities & Nascent Technical Debt Remediation:**
  - Extracted shared helper `resolveEffectiveWorkspaceId(activeScopeId, workspaces, currentUserId)` in `apps/web/src/components/shellScopeOptions.ts` to eliminate ad-hoc `workspaces[0]` resolutions scattered across `inbox`, `catalog`, `processes`, `finops`, `workspaces`, `gates`, `ShellFederatedSearchModal`, and `useShellAutonomousSupervision`.
  - Replaced `buildDoubleScopeSelectorState` with `buildUnifiedScopeSelectorState` producing typed groups (`Personnel`, `<Nom Équipe / Direction>`, `Tous mes espaces`) consumed identically by `FourZoneSidebarRail` (Desktop) and `MobileShellNavigationDrawer` (Mobile).
  - Split files exceeding `350` lines touched by this Story:
    - `packages/ui/src/primitives/DesignSystemControls.tsx` (`362` L $\rightarrow$ `< 310` L by extracting `OrciaAlertBanner` into `OrciaAlertBanner.tsx` with re-export).
    - `apps/web/src/routes/settings.tsx` (`318` L $\rightarrow$ `< 290` L).
    - `apps/web/src/routes/SettingsAiModelsSection.tsx` (`423` L $\rightarrow$ `< 280` L by extracting `useAiModelsSectionController.ts`).
    - `apps/web/src/routes/SettingsPacksSection.tsx` (`385` L $\rightarrow$ `< 290` L by extracting `useSettingsPacksController.ts`).
    - `apps/web/src/features/admin/connectors/EnterpriseConnectorsSettingsSection.tsx` (`386` L $\rightarrow$ `< 290` L by extracting `useEnterpriseConnectorsController.ts`).
    - `apps/web/src/features/ontology/index.tsx` (`386` L $\rightarrow$ `< 320` L by extracting `OntologyConceptCreateCard.tsx`).
    - `apps/web/src/features/workspaces/WorkspaceStudioCardsAndDetailView.tsx` (`490` L $\rightarrow$ `< 340` L by extracting `WorkspaceStudioSummaryCard.tsx`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No PostgreSQL 18 schema changes required for this Story (`org_units`, `workspaces`, `iam_accounts`, and `users` tables already have all required columns).

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/permissions/org_delegation_scope.py` & `org_delegation.py`:
  - Full preservation of `compute_managed_org_scope` (`governed_bu_ids`, `direct_led_team_ids`, `editable_unit_ids`, `led_bu_root_ids`) and `compute_org_unit_capabilities` to keep strict mutation (`403`) and `/activity` & `FinOps` log isolation.

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/_org_units_delegation_helpers.py` (`filter_and_annotate_org_units`):
  - Removed the read exclusion filter (`if not scope.is_platform_admin and not scope.is_global_reader and s.id not in scope.visible_unit_ids: continue`) so `GET /api/v1/org-units` returns the full organizational tree to any authenticated user (`CONTRIBUTOR`, `OBSERVER`, `SECOPS`, `ONTOLOGY_LEAD`, `TEAM_LEAD`, `BU_LEAD`, `PLATFORM_ADMIN`), with `can_edit=False, can_create_child=False, can_delete=False, can_manage_members=False, can_manage_ontology_leads=False, can_invite_users=False` on any node without delegation.
  - Strict preservation of all `403` guards (`enforce_org_create_delegation`, `enforce_org_patch_delegation`, `enforce_org_delete_delegation`, `assert_can_invite_org_user`).
- OpenAPI contracts: no OpenAPI schema changes (`OrgUnitsListResponse` and `OrgUnitResponse` unchanged).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
1. **9-Entry Menu & `Administration`:**
   - `packages/ui/src/primitives/FourZoneShellTypes.ts` & `packages/ui/src/components/icons/iconRegistry.ts`: added `"organization"` in `EightFixedMenuKey`, `ORCIA_EIGHT_MENU_ICON_NAMES` (`"organizationBu"`), and `DEFAULT_EIGHT_FIXED_MENU_ENTRIES` right after `spaces`.
   - `apps/web/src/i18n/locales/shell_and_search_labels.ts`, `admin_and_studio_labels.ts`, `fr.ts`, `en.ts`, `epic18_sources_labels.ts`: added `organization` (`"Mon Organisation"` / `"My Organization"`), renamed `configuration` to `"Administration"`, updated `/settings` titles/subtitles to `"Administration de la plateforme"` / `"Platform Administration"`.
   - `apps/web/src/stores/settingsRbacResolver.ts`: added `canMutateMyOrganization(session)` (restricted to `PLATFORM_ADMIN`, `BU_LEAD`, `BU_DIRECTOR`, `TEAM_LEAD` excluding `readOnlyObserver`) and opened `canAccessMyOrganization` to all authenticated users.
   - `apps/web/src/components/ShellContainer.tsx`, `shellScopeOptions.ts`, `shellPresets.ts`, `shellBreadcrumbBuilders.ts`, `platformSetupAccostage.ts`: `organization` visible to 100% of authenticated users (disabled only during Day 0 pre-admin `!adminCreated`), kept `configuration`/`Administration` hidden outside `PLATFORM_ADMIN | SECOPS`, direct `Mon Organisation` breadcrumb on `/organization`.
   - `apps/web/src/routes/organization.tsx` & `SettingsOrganizationUnitsBlock.tsx`: read-only tree display with `organization-readonly-access-banner` when user has no mutation rights (`!canMutate`), and mutation buttons disabled according to `can_*`.
   - `apps/web/src/routes/settings.tsx` (`< 290` L): removed 6th button `settings-open-organization-link` from `settings-domain-tabs` to keep strictly 5 tabs, while retaining `/settings?tab=organization -> /organization` redirect.
2. **Bug 8 — TopBar `[O] ORCIA › <Screen>` & Sidebar duplicate removal:**
   - `packages/ui/src/primitives/FourZoneSidebarRail.tsx`: removed `sidebar-brand-logo` block at top of Sidebar; kept only the collapse control (`sidebar-rail-toggle-btn`).
   - `packages/ui/src/primitives/FourZoneTopHeaderSection.tsx` & `FourZoneDirectionCShell.tsx`: added clickable `[O] ORCIA` link/button (`data-testid="topbar-orcia-home-link"`) at top-left of `TopHeaderBar` navigating to `/cockpit`, followed by `›` chevron and active screen breadcrumb without duplicating `"ORCIA"`.
3. **Bug 7 — Single grouped `Espace actif` selector & multi-screen wiring:**
   - `packages/ui/src/primitives/FourZoneSidebarRail.tsx` & `MobileCompanionBottomBar.tsx`: replaced the double `<select>` with a single `<select data-testid="sidebar-workspace-selector">` structured with `<optgroup>` (`Personnel`, `<Nom Équipe / BU>`, `Tous mes espaces` `scope-global` option).
   - `apps/web/src/components/useShellContainerState.ts`, `shellScopeOptions.ts`, `platformSetupWorkspaces.ts`, `shellPresets.ts`: `localStorage` persistence (`orcia.shell.active_scope_id.v1`) with clean reset if stored ID no longer exists after `db:reset`; purged hardcoded `"Plateforme Globale ORCIA"` in favor of i18n keys; extracted `resolveEffectiveWorkspaceId(activeScopeId, workspaces, currentUserId)` and wired into `useInboxPanelController.ts`, `catalog/index.tsx`, `ProcessesHubPage.tsx` (+ `WorkflowFiveBlocksCanvas.tsx`), `useFinopsDashboardController.ts`, `workspaces/index.tsx`, `ShellFederatedSearchModal.tsx`, `useShellAutonomousSupervision.ts`.
4. **Bug 5 — Removal of `Active context` & header `ⓘ` icons:**
   - Removed `cockpit-active-scope-badge` in `apps/web/src/features/cockpit/index.tsx`.
   - Removed `<ContextualInfoTriggerButton />` in `DesignSystemControls.tsx` (`OrciaSectionCard`) and in all main card headers across business screens (`cockpit`, `SettingsAiModelsSection`, `SettingsOrganizationUnitsBlock`, `ProcessesHubPage`, `WorkflowStudioHeaderBar`, `SavedConversationsAndThreadView`, `WorkspaceStudioCardsAndDetailView`, `WorkspaceSourcesRagTab`, `WorkspaceGlossaryAndOntologyTab`, `FinopsGovernanceDashboardView`, `FinopsRemoteMcpServicesTab`, `FinopsHumanMasteryTab`, `FinopsAutonomousGovernanceSection`, `ActivityLogExplorerView`, `AssistantFoldersAndCollaborativeThreadView`, `ModuleWorkspaceView`, `ontology/index.tsx`, `SettingsPacksSection`, `EnterpriseConnectorsSettingsSection`, `IamNativeRoleMatrixCard`, `OrciaDocumentationProcessCard`, `SimplifiedProcessBuilderSection`).

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
*(Test changes handled by an independent QA subagent after application implementation.)*
- **Layer 1a (Python `tests/unit/`):** `tests/unit/test_story_20_1_org_delegation_and_audit_scope.py` (verify `GET /api/v1/org-units` for all roles with `can_* = False` outside delegation and `403` on out-of-scope mutations).
- **Layer 1b (Vitest `packages/ui/src/__tests__/` & `apps/web/src/__tests__/`):** `four-zone-shell-and-cockpit.test.tsx`, `story-17-1-wireframe-icons-and-shell-rail.test.tsx`, `story-23-5-sobriety-and-login-brand.test.tsx`, `icon-registry-centralization.test.tsx`, `direction-c-shell-mobile-companion-and-dynamic-help.test.tsx`, `story-20-1-mon-organisation-and-scoped-activity.test.tsx`, `story-23-5-sobriety-and-citations-wiring.test.tsx`, `i18n-and-shell.test.tsx`, `shell-desktop-viewport-scroll-lock-audit.test.tsx`, `scope-switcher-and-org-sync.test.tsx`.
- **Layer 2 (`tests/integration/api/`):** `test_story_20_1_org_delegation_and_audit_postgres18.py`.
- **Layer 3 (Contracts & Static):** `ruff check`, `mypy --strict`, `lint-imports`, `scripts/export_openapi.py --check`, `pnpm turbo run lint typecheck`.
- **Layer 5 (Playwright E2E `apps/web/e2e/`):** `directionCSobrietyAssertions.ts`, `15-organization-iam-secops-inbox-and-observer.spec.ts`, `07-spaces-org-and-workspace-persistence.spec.ts`, `shell.spec.ts`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created and Modified Files (`wc -l`)

#### Backend (`apps/api`)
- `apps/api/src/orcia_api/routers/_org_units_delegation_helpers.py` (`283` L): opened read access to full tree on `GET /api/v1/org-units` for every authenticated user (`can_* = False` outside delegation, mutations strictly protected with `403`).

#### Design System (`packages/ui`)
- `packages/ui/src/components/icons/iconRegistry.ts` (`291` L): added `organization: "organizationBu"` icon in `ORCIA_EIGHT_MENU_ICON_NAMES`.
- `packages/ui/src/primitives/FourZoneShellTypes.ts` (`177` L): added `"organization"` in `EightFixedMenuKey` and `DEFAULT_EIGHT_FIXED_MENU_ENTRIES` right after `spaces`, added `UnifiedScopeOptionGroup`, unified selector props, and `onNavigateHome`.
- `packages/ui/src/index.ts` (`760` L): exported `UnifiedScopeOptionGroup`.
- `packages/ui/src/primitives/useFourZoneShellHotkeys.ts` (`29` L, created): extracted keyboard shortcuts hook from `FourZoneDirectionCShell.tsx`.
- `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` (`344` L): forwarded `onNavigateHome` and unified selector props to rail and topbar.
- `packages/ui/src/primitives/FourZoneSidebarRail.tsx` (`290` L): removed `sidebar-brand-logo` at top of rail, kept collapse control, replaced 2 selectors with `<select data-testid="sidebar-workspace-selector">` grouped by `<optgroup>`, `py-1.5` density adjustment to fit in `1440×900`.
- `packages/ui/src/primitives/MobileCompanionBottomBar.tsx` (`272` L): aligned mobile drawer with unified selector and 9 entries.
- `packages/ui/src/primitives/FourZoneTopHeaderSection.tsx` (`317` L): added clickable `topbar-orcia-home-link` (`[O] ORCIA`) at far left toward `/cockpit` followed by `›` and deduplicated breadcrumb.
- `packages/ui/src/primitives/OrciaAlertBanner.tsx` (`77` L, created): extracted from `DesignSystemControls.tsx`.
- `packages/ui/src/primitives/DesignSystemControls.tsx` (`281` L): removed `<ContextualInfoTriggerButton />` in `OrciaSectionCard` and re-exported `OrciaAlertBanner`.
- `packages/ui/src/primitives/finops/FinopsGovernanceDashboardView.tsx` (`288` L), `FinopsRemoteMcpServicesTab.tsx` (`215` L), `FinopsHumanMasteryTab.tsx` (`293` L), `FinopsAutonomousGovernanceSection.tsx` (`276` L), `ActivityLogExplorerView.tsx` (`337` L), `AssistantFoldersAndCollaborativeThreadView.tsx` (`295` L): removed floating `ⓘ` icons from main card headers.

#### Frontend SPA (`apps/web`)
- `apps/web/src/i18n/locales/shell_and_search_labels.ts` (`648` L), `admin_and_studio_labels.ts` (`250` L), `epic18_sources_labels.ts` (`300` L), `fr.ts` (`355` L), `en.ts` (`355` L): added `organization` entry, renamed visible `Configuration` $\rightarrow$ `Administration`, updated unified space selector labels.
- `apps/web/src/stores/settingsRbacResolver.ts` (`169` L), `authSessionStore.ts` (`349` L), `platformSetupAccostage.ts` (`217` L): added `canMutateMyOrganization`, opened `canAccessMyOrganization` to all authenticated users.
- `apps/web/src/components/platformSetupWorkspaces.ts` (`257` L), `shellPresets.ts` (`199` L), `shellBreadcrumbBuilders.ts` (`175` L), `shellZone4HelpWiring.tsx` (`106` L): purged hardcoded `"Plateforme Globale ORCIA"`, deduplicated breadcrumbs, and decoupled `/organization` from `/configuration`.
- `apps/web/src/components/shellUnifiedScope.ts` (`119` L, created), `shellScopeOptions.ts` (`250` L), `shellBreadcrumbAndScope.ts` (`213` L), `useShellContainerState.ts` (`178` L), `ShellContainer.tsx` (`275` L): `resolveEffectiveWorkspaceId`, `buildUnifiedScopeSelectorState`, `localStorage` persistence and reset when stored ID is stale after `db:reset`, Day 0 pre-admin disabling of `organization`.
- `apps/web/src/routes/settings.tsx` (`278` L): removed 6th link `settings-open-organization-link` (strictly `5` tabs in `settings-domain-tabs`) and `Administration` title/description.
- `apps/web/src/routes/organization.tsx` (`83` L), `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` (`221` L): read-only display (`organization-readonly-access-banner`) outside delegation, hiding/disabling mutations per `can_*`, removed `ⓘ`.
- `apps/web/src/routes/SettingsAiModelsSection.tsx` (`153` L), `useAiModelsSectionController.ts` (`244` L, created), `SettingsPacksSection.tsx` (`344` L), `settingsPacksPresets.ts` (`34` L, created): removed `ⓘ` and split under `350` L.
- `apps/web/src/features/cockpit/index.tsx` (`286` L): removed `cockpit-active-scope-badge` and header `ⓘ` icons.
- `apps/web/src/features/inbox/useInboxPanelController.ts` (`328` L), `InboxNotificationsCenterView.tsx` (`260` L), `SavedConversationsAndThreadView.tsx` (`325` L): wired `resolveEffectiveWorkspaceId` and removed `ⓘ`.
- `apps/web/src/features/catalog/index.tsx` (`252` L): wired `resolveEffectiveWorkspaceId` and `Administration` label.
- `apps/web/src/features/processes/ProcessesHubPage.tsx` (`315` L), `ProcessStudioAndPackAuthoringSection.tsx` (`233` L), `execution/InteractiveRunDrawer.tsx` (`280` L), `execution/useInteractiveProcessRunController.ts` (`349` L), `execution/interactiveRunFormatters.ts` (`89` L), `studio/WorkflowFiveBlocksCanvas.tsx` (`288` L), `studio/WorkflowStudioHeaderBar.tsx` (`249` L), `studio/WorkflowOrchestrationModeSelector.tsx` (`168` L): wired `resolveEffectiveWorkspaceId` and removed `ⓘ`.
- `apps/web/src/features/finops/useFinopsDashboardController.ts` (`297` L): synchronized `selectedScope` with `activeScopeId` on mount and on every sidebar selection.
- `apps/web/src/features/workspaces/index.tsx` (`233` L), `WorkspaceStudioCardsAndDetailView.tsx` (`241` L), `WorkspaceStudioSummaryCard.tsx` (`264` L, created), `WorkspaceSourcesRagTab.tsx` (`319` L), `WorkspaceGlossaryAndOntologyTab.tsx` (`340` L): wired `resolveEffectiveWorkspaceId`, extracted card under `350` L, and removed `ⓘ`.
- `apps/web/src/components/ShellContextualHelpColumn.tsx` (`169` L, QA fix): removed conditional lock `activeHelpSectionId ? ... : undefined` to keep per-route targeted contextual help sections in Zone 4 (`iam-role-grants`, `ai-models-overview`, `packs-overview`, `audit-overview`) even without floating `ⓘ` buttons in cards.
- `apps/web/src/features/admin/organization/InviteOrganizationUserModal.tsx` (`251` L, QA fix): `wasOpenRef` guard in the invitation modal initialization effect so reference refreshes of `invitableUnits` (background polling/SSE) never clear `displayName` or `email` mid-typing.
- `apps/web/src/features/gates/index.tsx` (`108` L), `OrciaDocumentationProcessCard.tsx` (`295` L), `orciaDocProcessTemplates.ts` (`114` L, created), `admin/index.tsx` (`89` L), `admin/iam/IamNativeRoleMatrixCard.tsx` (`209` L), `admin/connectors/EnterpriseConnectorsSettingsSection.tsx` (`298` L), `admin/connectors/useEnterpriseConnectorsController.ts` (`113` L, created), `ontology/index.tsx` (`189` L), `ontology/useOntologyFeatureController.ts` (`172` L, created), `components/ModuleWorkspaceView.tsx` (`111` L), `SimplifiedProcessBuilderSection.tsx` (`177` L), `ShellFederatedSearchModal.tsx` (`211` L), `useShellAutonomousSupervision.ts` (`78` L): wired `resolveEffectiveWorkspaceId`, removed `ⓘ`, `Administration` labels, and split `< 350` L.

#### Created / Updated Tests (`Independent QA`)
- Python Backend:
  - `tests/unit/test_story_20_1_org_delegation_and_audit_scope.py` (updated for read-only tree `GET /api/v1/org-units` outside delegation + `403` mutations)
  - `tests/unit/test_story_25_2_org_units_read_access.py` (created — `CONTRIBUTOR`, `OBSERVER`, `ONTOLOGY_LEAD`, `SECOPS` read-only with `can_* == False` and `403` on mutations/invitations)
  - `tests/security/test_story_20_1_delegation_and_audit_isolation.py` (updated — read-only isolation + `READ_ONLY_OBSERVER` rejection)
  - `tests/integration/api/test_story_20_1_org_delegation_and_audit_postgres18.py` (updated — real `CONTRIBUTOR` & `READ_ONLY_OBSERVER` cases against PG18 `create_app()` without `dependency_overrides`)
- Frontend Vitest (`@orcia/ui` & `@orcia/web`):
  - `@orcia/ui`: `four-zone-shell-and-cockpit.test.tsx`, `icon-registry-centralization.test.tsx`, `story-17-1-wireframe-icons-and-shell-rail.test.tsx`, `story-23-5-sobriety-and-login-brand.test.tsx`
  - `@orcia/web`: `setup/orgUnitsReadAndInviteHandlers.ts`, `design-system-look-and-feel-isolation.test.tsx`, `direction-c-shell-mobile-companion-and-dynamic-help.test.tsx`, `i18n-and-shell.test.tsx`, `shell-desktop-viewport-scroll-lock-audit.test.tsx`, `story-17-1-settings-5-tabs-and-rbac.test.tsx`, `story-20-1-mon-organisation-and-scoped-activity.test.tsx`, `story-23-3-zone4-route-fidelity-and-no-unauth-resolve.test.tsx`, `story-24-5-accostage-routes-navigation-and-day0.test.tsx`
  - `apps/web/src/__tests__/story-25-2-shell-9-items-org-admin-and-unified-scope.test.tsx` (created under real `<RouterProvider>` — 9 entries, `[O] ORCIA`, read-only `Mon Organisation` vs 5-tab `Administration`, unified `sidebar-workspace-selector` + F5 + propagation + `InviteOrganizationUserModal` input stability)
- Playwright E2E (`apps/web/e2e/`): `support/directionCSobrietyAssertions.ts`, `support/processAndAssistantHelpers.ts`, `shell.spec.ts`, `07-spaces-org-and-workspace-persistence.spec.ts`, `15-organization-iam-secops-inbox-and-observer.spec.ts`, `19-orchestration-whatif-replay-and-gates.spec.ts`, `21-assistant-citations-v5-audit-help-showcase.spec.ts`.

### 3.2 Metrics, Static Gates & Coverage (`AD-17`)
- **Story 25.2 Targeted Coverage (`pytest ... --cov=orcia_core.permissions.org_delegation --cov=... --cov-fail-under=90`, 17 unit, security & real PG18 integration tests):** **`95.63%`** (`349` statements / `86` branches: `models.py` `99%`, `org_delegation.py` `93%`, `org_delegation_invitations.py` `100%`, `org_delegation_scope.py` `95%`, `role_matrix.py` `94%`).
- **Global Python Suite (`tests/unit tests/security tests/evals`):** **`1041 passed`** (`0` failed, `0` skipped — standalone `orcia-core` coverage excluding `tests/integration`: `83.64%` as `_internal/sql_*.py` adapters are covered in Layer 2).
- **Layer 2 — Real PG18 Integration (`tests/integration/api/test_story_20_1_org_delegation_and_audit_postgres18.py`):** **`1 passed`** (`28.55s`, real `create_app()` + `lifespan` on `pgvector/pgvector:pg18`, `0` overrides).
- **Layers 1b & 3 JS/TS (`pnpm turbo run lint typecheck test`):** **`9 successful, 9 total`** (`@orcia/api-client`: `3/3` files `20/20`, `@orcia/ui`: `34/34` files `136/136`, `@orcia/web`: `63/63` files `248/248`, ESLint + `tsc --noEmit` + `check-feature-boundaries` with `0` errors).
- **Static Quality & Architecture:**
  - `.venv/bin/ruff check . && .venv/bin/ruff format --check .`: **PASS** (`All checks passed!`, `1328 files already formatted`)
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **PASS** (`Success: no issues found in 577 source files`)
  - `.venv/bin/lint-imports`: **PASS** (`Contracts: 5 kept, 0 broken.`, `620` files, `4481` dependencies)
  - `.venv/bin/python scripts/export_openapi.py --check`: **PASS** (`exit code 0`, `0-diff`)
  - `lint_spine.py`: **PASS** (`ok: true, total_findings: 0`)
- **Layer 5 — Playwright E2E (`--project=desktop-cockpit`, `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-story-25-2`):** on `shell.spec.ts`, `00-stack-smoke.spec.ts`, `01-day0-boot-and-f5-persistence.spec.ts`, `07-spaces-org-and-workspace-persistence.spec.ts`, `09-pack-builder-and-contextual-help.spec.ts`, `12-finops-and-audit-provenance.spec.ts`, and `15-organization-iam-secops-inbox-and-observer.spec.ts`: **`17 passed, 1 skipped (mobile-only test in 12-finops), 0 failed (3.8m)`**.

### 3.3 Vertical Validation (`AD-17` & Guards)
1. **Layer 1a & Security:** opening `GET /api/v1/org-units` returns the organizational tree in read-only mode with all `can_*` flags set to `False` for `CONTRIBUTOR`, `OBSERVER`, `ONTOLOGY_LEAD`, and `SECOPS`, while all mutation and invitation routes return `403` (`ERR_OBSERVER_MODE_READ_ONLY` in observer mode).
2. **Layer 1b & UI Guards:** full audit under real `<RouterProvider>` (`0` `isJsdom` shortcuts), validation of `9` fixed entries, `[O] ORCIA`, 5-tab `Administration` isolation (single desktop row), unified `sidebar-workspace-selector` (`F5` survival + propagation), and preservation of Zone 4 contextual help sections and input stability in the invitation modal.
3. **Layer 2 & Layer 5:** end-to-end verification on ephemeral PostgreSQL 18 + Redis 7.4 (`17/17` Desktop scenarios green): `[O] ORCIA` click $\rightarrow$ `/cockpit`, `0` vertical overflow (`1440×900`), `Mon Organisation` accessible read-only to `OBSERVER`, selection and `F5` persistence of `sidebar-workspace-selector` across `/spaces` $\rightarrow$ `/finops` $\rightarrow$ `/spaces`.
4. **Documentation & Catalog Closure:** updated `capabilities.yaml` (`CAP-058`, `CAP-060`, `CAP-203`), `sprint-status.yaml` (`done`), `tech-lead-reports/README.md`, `sync_site_catalog.py --check` (`0` errors), and `check_implementation_docs.py` (`0` errors).
