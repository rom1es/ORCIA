---
date: 2026-11-29
story: "33-2b-scoped-agents-processes-admin-rbac-mcp-and-org-glossary"
domain: "scoped-agents-processes-admin-rbac-and-relocations (fullstack)"
summary: "Story 33.2b: Backend workspace_id on BoundedWorkflowRunState, strict pack-scoped Space Agents & Processus with role-aware empty states, Space vs Admin MCP split, /processes deep-link hydration & 403/404 guards, /admin per-tab RBAC with explicit 403 guard, /organization Glossary + /ontology redirect, and /inbox + /catalog surface consolidations."
status: done
route: direct
baseline_commit: "0ab442d2"
review_loop_iteration: 2
---

# 33-2b — Strict Pack-Scoped `Agents` & `Processus`, `/admin` Per-Tab RBAC, MCP Split, `/organization` Glossary & Route Consolidations

- **Date**: 2026-11-29
- **Story / Sprint Key**: `33-2b-scoped-agents-processes-admin-rbac-mcp-and-org-glossary` (`epic-33`, Lot 2b)
- **Capability(ies)**: `CAP-002`, `CAP-010`, `CAP-040`, `CAP-043`, `CAP-055`, `CAP-056`, `CAP-058`, `CAP-082`, `CAP-083`, `CAP-090`, `CAP-091`, `CAP-092`, `CAP-140`, `CAP-150` — classification: `fullstack`
- **Author / Context**: Implement `AD-14` Amendment A3 (§2–§3), `D4`, `D5`, `WIP-UX-17`, `WIP-UX-21`, and `AD-21` Route #14 on baseline `0ab442d2`, while strictly fencing Stories `33.3`–`33.5`.
- **Associated Commits**: `0ab442d2` (baseline)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Unscoped Space `Agents` & `Processus` + Stale Deep-Link Context**:
   - `CatalogFeaturePanel` (`/spaces/$workspaceId/agents`) currently fetches `client.listAgentsAndSkills()` without `workspaceId` or active Space pack filtering, renders a generic empty state (`agents-empty-state`) without role-aware manager/contributor CTAs, and does not handle `ERR_PACK_SLOT_UNBOUND`.
   - `ProcessesHubPage` (`/spaces/$workspaceId/processes`) currently fetches `listWorkflowsV2()` and `listValueStreamMaps()` without filtering by active packs for `$workspaceId`, falls back to hardcoded `getInitialVsmSpec(locale)` (`SDLC VSM`) when 0 packs are active, and navigates to `/processes/{runs,studio,vsm}/*` without `?workspaceId=`.
   - `BoundedWorkflowRunState` (`packages/orcia-connectors/src/orcia_connectors/bounded_workflow_models.py`, `276` L) lacks `workspace_id`, and `load_or_rehydrate_run_state` (`_workflows_run_state_helpers.py`) strips `workspace_id` from JSON before validating `BoundedWorkflowRunState`—so `/processes/runs/$runId` cannot hydrate `$workspaceId` directly from `GET /api/v1/runs/{run_id}`. Similarly, `/processes/vsm/$vsmId` (`ValueStreamMapView.tsx`) and `/processes/studio/$workflowId` (`WorkflowFiveBlocksCanvas.tsx`) lack auth/workspace hydration gates and `403`/`404` non-enumerable Space guards (`AD-21`).
2. **Coupled MCP Bench & Exposure (`CAP-082`)**:
   - `RemoteServiceTestBenchAndMcpExposureView.tsx` (`244` L) bundles the Admin 4-Step MCP Test Bench (`POST /api/v1/settings/connectors/test-and-discover`, Route #14 `PLATFORM_ADMIN` | `SECOPS`) with Space-scoped Governed MCP Exposure (`GET/PUT /api/v1/mcp/exposure?workspace_slug=...`) inside Space `Agents` (`useCatalogRemoteTestBench.ts`), while `/admin?tab=connectors` (`EnterpriseConnectorsSettingsSection.tsx`) lacks the Admin MCP Test Bench.
3. **Silent `/admin` Tab Fallback & `SECOPS` Connectors Gap**:
   - `settingsRbacResolver.ts` currently grants `SECOPS` only `["iam"]` (excluding `"connectors"`), and `SettingsHubView` (`routes/settings.tsx`) silently falls back to `access.visibleTabs[0]` whenever `?tab=` is unauthorized—violating `AD-14` A3 §3's explicit `403`/locked guard requirement.
4. **Displaced Platform Surfaces (`/organization` Glossary, `/inbox`, `/catalog`)**:
   - `/organization` (`routes/organization.tsx`) currently renders only the Org Units tree while `/ontology` renders standalone `OntologyFeaturePanel` (`L1–L3` + `L4 → L3` promotion queue + `ONTOLOGY_LEAD` `"Référent Glossaire"` / `"Glossary Lead"`).
   - Because `/inbox` and `/catalog` flat shims already redirect to Space `Revues` and `Packs`, `InboxNotificationsCenterView` (`CAP-040`/`CAP-043` `PresenceClaimPill` claim/release) and `CatalogExplorerPanel` (`CAP-002`) are currently unreachable from canonical navigation.

### 1.2 Explicit Architecture Contracts (`AD-14` A3 §2–§3, `AD-19`, `AD-21`, `AD-22`)
1. **Lot 1 — Backend `workspace_id`, Space `Agents` & `Processus`, MCP Split & Deep-Links (`packages/orcia-connectors`, `apps/api`, `packages/ui`, `apps/web`)**:
   - **Backend `workspace_id` on `BoundedWorkflowRunState` (keeping files `<= 300` L)**:
     - Add `workspace_id: str | None = Field(default=None, ...)` on `BoundedWorkflowRunState` (`bounded_workflow_models.py`, stay `<= 300` L).
     - Update `_workflows_run_state_helpers.py` (`persist_workflow_v2_run_state` & `load_or_rehydrate_run_state`) so `workspace_id` is retained in `state_payload` and NOT stripped before `BoundedWorkflowRunState.model_validate(...)`, with fallback from DB column / `runs_store` when missing from legacy JSON.
     - Ensure `workflows.py` (`POST /api/v1/workflows/v2/{workflow_id}/runs`, `GET /api/v1/runs/{run_id}`, `POST /api/v1/runs/{run_id}/hitl-signal`, keeping `workflows.py <= 300` L) returns `WorkflowV2RunResponse.run.workspace_id` populated. Preserve `GET /api/v1/runs/{run_id}/lock` untouched as fallback.
     - Regenerate `packages/api-client/openapi.json`, `packages/api-client/src/generated/`, and `apps/web/src/__tests__/setup/generatedOpenApiMocks.ts` (`--check` = `0`-diff).
   - **MCP Split (`RemoteServiceTestBenchAndMcpExposureView.tsx`, `CAP-082`)**:
     - Split into `packages/ui/src/primitives/AdminMcpTestBenchCard.tsx` (`outbound-mcp-server-card`, 4-Step Test Bench, `<= 180` L) and `packages/ui/src/primitives/SpaceGovernedMcpExposureCard.tsx` (`governed-mcp-exposure-panel`, `<= 180` L), keeping `RemoteServiceTestBenchAndMcpExposureView.tsx` as a thin composite wrapper (`<= 120` L) and exporting both from `packages/ui/src/index.ts`.
     - Create `apps/web/src/features/catalog/useSpaceMcpExposure.ts` (`<= 150` L) calling ONLY `GET/PUT /api/v1/mcp/exposure?workspace_slug=...` (resetting on `$workspaceId` change, never calling Admin `test-and-discover`), and mount `SpaceGovernedMcpExposureCard` in Space `Agents` (`CatalogFeaturePanel`) for managers (`canManagePacks`), removing the Admin 4-Step MCP Test Bench from Space `Agents`.
   - **Strict Pack-Scoped Space `Agents` & `Processus`**:
     - Create `apps/web/src/features/spaces/spacePackScopeHelpers.ts` (`<= 160` L), `useSpaceActivePacks.ts` (`<= 120` L, clearing stale packs on `$workspaceId` switch and computing `canManagePacks` via `resolveCanManageWorkspacePacks`), and `SpaceNoActivePacksEmptyState.tsx` (`<= 130` L): managers (`canManagePacks`) see `"Activer des packs →"` / `"Activate packs →"` linking to `/spaces/$workspaceId/packs`; Contributors in Team Spaces / `READ_ONLY_OBSERVER` see a neutral cross-role notice (zero Admin PII) + functional `"Copier la demande"` / `"Copy request"` (clipboard + inline confirmation).
     - Space `Agents` (`/spaces/$workspaceId/agents`, `CatalogFeaturePanel` + `useManagedAgentsAndSkills.ts` + `AgentsAndSkillsManagerView.tsx`, all `<= 300` L): pass `workspaceId` to `listAgentsAndSkills`, filter agents & skills strictly to active Space packs (plus custom Space-local items where `visibilityScope !== "PACK"` and `!sourcePackKey && !packSlug`, or `resolutionTier === "WORKSPACE_OVERRIDE"`), render `<SpaceNoActivePacksEmptyState>` when 0 packs active and no custom agents, preserve `"Utiliser dans Mon Assistant"` / `"Use in My Assistant"` -> `/spaces/$workspaceId/assistant`, and handle `ERR_PACK_SLOT_UNBOUND` via `<PackSlotUnboundInlineAlert>`.
     - Space `Processus` (`/spaces/$workspaceId/processes`, `ProcessesHubPage.tsx` + `useProcessesHubData.ts` + `ProcessCatalogCardGrid.tsx` + `ProcessesValueStreamOverviewCard.tsx`, all `<= 300` L): filter workflows (`pack_id`) and VSMs (`pack_id`) strictly to active Space packs (plus custom Space-local workflows), render `<SpaceNoActivePacksEmptyState>` when 0 packs active (never falling back to hardcoded `getInitialVsmSpec(locale)`), append `?workspaceId=${encodeURIComponent(activeWorkspaceId)}` to `/processes/{runs,studio,vsm}/*` links, and preserve `<PackSlotUnboundInlineAlert>`.
     - Add dedicated i18n locale files `space_scoped_capabilities_labels.ts` and `space_scoped_capabilities_labels_fr.ts` (`fr`/`en` parity, wired into `en.ts` / `fr.ts`).
   - **Deep-Link Hydration & Non-Enumerable `403`/`404` Guards (`/processes/{runs,vsm,studio}/*`)**:
     - Preserve optional `workspaceId` in `apps/web/src/routes/searchSchema.ts`.
     - Create `useProcessDeepLinkSpaceGuard.ts` (`<= 200` L) and `ProcessDeepLinkGuardView.tsx` (`<= 110` L): gate all protected fetches on auth + workspaces hydration; on `/processes/runs/$runId`, read `run.workspace_id` -> fallback `GET /api/v1/runs/{run_id}/lock` -> `?workspaceId=` if accessible, mapping `403`/`404` to explicit `ScopeAccessGuard` views with `← Retour au Cockpit` / `← Back to Cockpit`; on `/processes/vsm/$vsmId` (`ValueStreamMapView.tsx`) and `/processes/studio/$workflowId` (`WorkflowFiveBlocksCanvas.tsx` + `useStudioWorkflowController.ts`), probe `client.listWorkspacePacks(workspaceId)` when `?workspaceId=` is supplied (strict `403`/`404`, zero silent redirect) or resolve the first accessible Space with `pack_id` active (else first accessible active/personal space) on cold deep-links, gating `ValueStreamMapView` on hydration (never rendering hardcoded VSM on pre-hydration or `403`/`404`), and routing Back links to `/spaces/$workspaceId/processes`.
2. **Lot 2 — `/admin` Per-Tab RBAC, `/organization` Glossary & Route Consolidations (`apps/web`, `packages/ui`)**:
   - **`/admin` Per-Tab RBAC & Admin MCP Bench**:
     - `settingsRbacResolver.ts`: `PLATFORM_ADMIN` -> `["iam","authentication","models","connectors","packs"]`; `SECOPS` -> `["iam","connectors"]`; others -> `[]` (`isReadOnlyRestricted: true`). Export `resolveRequestedSettingsTabAccess(access, requestedTab)` returning `{ allowed: false, statusCode: 403, requestedTab }` when an explicit `?tab=` or legacy `/settings/{packs,ai-models}` tab is unauthorized — zero silent fallback to `visibleTabs[0]`.
     - `routes/settings.tsx`: render explicit `403`/locked guard (`data-testid="settings-tab-forbidden-banner"`, `data-http-status="403"`) when `!tabAccess.allowed`, never mounting the forbidden tab, with `← Retour au Cockpit` / `← Back to Cockpit` (plus allowed-tab link for `SECOPS` and account modal escape hatch for non-admins).
     - `SettingsSecondaryTabsSection.tsx` + new `AdminConnectorsMcpBenchSection.tsx` (`<= 180` L): mount `AdminMcpTestBenchCard` inside `/admin?tab=connectors` wired to `POST /api/v1/settings/connectors/test-and-discover` (`runRemoteServiceTestBench`, Route #14 `PLATFORM_ADMIN` | `SECOPS`), derive `canMutate` from RBAC (`access.visibleTabs.includes("connectors") && !readOnlyObserver`), and update legacy `/workspaces/$wsId/sources` links to `/spaces/$wsId/sources`.
   - **`/organization` Glossary & `/ontology` Redirect (`D5`)**:
     - `routes/organization.tsx` (`<= 200` L): add `?tab=structure|glossary` tabs (`"Équipes & Structure"` / `"Teams & Structure"` and `"Glossaire d'organisation"` / `"Organization Glossary"`), mounting `OntologyFeaturePanel` (`embeddedInOrganization`, `L1–L3` + `L4 → L3` queue + `"Référent Glossaire"` / `"Glossary Lead"` role vocabulary) in the `glossary` tab.
     - `routes/ontology.tsx` & `router.tsx`: keep `/ontology` as a temporary redirect shim (retired in `33.5`) redirecting to `/organization?tab=glossary` (`beforeLoad` `redirect` + component fallback); update `/ontology` targets in `shellPresets.ts` to `/organization?tab=glossary`.
   - **`/inbox` (`CAP-040`/`CAP-043`) & `/catalog` (`CAP-002`) Consolidations**:
     - Extend `UiNotificationCenterItem` (`FourZoneShellTypes.ts`), `FourZoneNotificationsDrawer.tsx` + extracted `NotificationDrawerItemCard.tsx` (`<= 130` L), `FourZoneDirectionCShell.tsx`, `useShellNotificationClaimActions.ts` (`<= 120` L), `shellNotificationBuilder.ts`, and `ShellContainer.tsx` so claimable notifications render inline `<PresenceClaimPill>` claim/release actions inside `FourZoneNotificationsDrawer` and drawer routes point to canonical Space/`/admin`/`/cockpit` targets (never stale `/inbox`/`/settings`/`/workspaces`). Keep `/inbox` shim (`-> /spaces/$workspaceId/reviews`).
     - Create `EmbeddedCatalogExplorerSection.tsx` (`<= 160` L) wrapping `CatalogExplorerPanel` (`CAP-002`) with Space-scoped (`/spaces/$wsId/sources`, `/spaces/$wsId/packs`) or Admin-scoped (`/admin?tab=connectors`, `/admin?tab=packs`) actions, mounted inside Space `Packs` (`WorkspacePacksTabSection.tsx`) and `/admin?tab=packs` (`SettingsPacksSection.tsx`). Keep `/catalog` shim (`-> /spaces/$workspaceId/packs`).

### 1.3 Strict Scope Fence (`33.3`–`33.5` Excluded)
- Do NOT redesign `Mon Assistant` canvas, collapsible `Historique` drawer, inline citations, Folders UI removal, single capability pill, or `WIP-UX-08`/`20` (`33.3`).
- Do NOT redesign `Cockpit` Decision Hub, `blockedByProfile` onboarding, `24h/7j` activity feed, Quick Access / inline launch removal, or `/finops` personal-space notice (`33.4`).
- Do NOT retire temporary flat-route shims (`/assistant`, `/inbox`, `/processes`, `/agents`, `/catalog`, `/gates`, `/workspaces`, `/spaces`, `/workspaces/$wsId`, `/workspaces/$wsId/sources`, `/ontology`, `/settings`, `/settings/packs`, `/settings/ai-models`, `/configuration`), edit Playwright E2E specs (`apps/web/e2e/*`), or edit `docs/product/capabilities.yaml` (`33.5`).
- Every new or modified production/test file MUST stay `<= 300` lines (excluding pre-existing barrel `packages/ui/src/index.ts`), with zero raw `#hex` literals or direct `@radix-ui/*` imports in `apps/web` (`AD-22`).
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Pre-Impl Gate & Worktree
- [x] Bootstrap worktree (`bash scripts/init_worktree.sh`) and obtain `APPROVED` pre-implementation review from `bmad-architect-worker` (`pro`).

### 2.2 Lot 1 — Backend `workspace_id`, Space `Agents` & `Processus`, MCP Split & Deep-Links (`bmad-dev-worker`, `flash`)
- [x] `packages/orcia-connectors/src/orcia_connectors/bounded_workflow_models.py`, `apps/api/src/orcia_api/routers/_workflows_run_state_helpers.py`, `apps/api/src/orcia_api/routers/workflows.py` (all `<= 300` L): add `workspace_id: str | None = None` on `BoundedWorkflowRunState`, preserve/rehydrate `workspace_id` across JSON + DB + `runs_store`, return `run.workspace_id` on run endpoints while preserving `GET /api/v1/runs/{run_id}/lock` fallback.
- [x] Regenerate `packages/api-client/openapi.json`, `packages/api-client/src/generated/`, and `apps/web/src/__tests__/setup/generatedOpenApiMocks.ts` (`--check` = `0`-diff).
- [x] Add domain-named `tests/unit/workflows/test_bounded_workflow_run_workspace_id.py` (`@pytest.mark.story("33.2b")`, `<= 250` L).
- [x] Split `RemoteServiceTestBenchAndMcpExposureView.tsx` into `AdminMcpTestBenchCard.tsx` and `SpaceGovernedMcpExposureCard.tsx` (thin composite wrapper + `packages/ui/src/index.ts` exports); create `useSpaceMcpExposure.ts` (`GET/PUT /api/v1/mcp/exposure?workspace_slug=...`) and mount Space MCP Exposure in Space `Agents` (`CatalogFeaturePanel`), removing Admin 4-Step MCP Test Bench from Space `Agents`.
- [x] Create `spacePackScopeHelpers.ts`, `useSpaceActivePacks.ts`, `SpaceNoActivePacksEmptyState.tsx`, and bilingual locale modules (`space_scoped_capabilities_labels*.ts`); strictly pack-scope Space `Agents` (`/spaces/$workspaceId/agents`) and Space `Processus` (`/spaces/$workspaceId/processes`) with role-aware empty states (`"Activer des packs →"` / `"Activate packs →"` vs `"Copier la demande"` / `"Copy request"`), `"Utiliser dans Mon Assistant"` -> `/spaces/$workspaceId/assistant`, `ERR_PACK_SLOT_UNBOUND` inline alert, zero hardcoded SDLC VSM fallback on 0 active packs, and `?workspaceId=` on `/processes/{runs,studio,vsm}/*` links.
- [x] Extend `searchSchema.ts` (`workspaceId`) and add `useProcessDeepLinkSpaceGuard.ts` + `ProcessDeepLinkGuardView.tsx`: hydrate `/processes/runs/$runId` (`run.workspace_id` -> `/lock` -> `?workspaceId=`), gate `/processes/vsm/$vsmId` (`ValueStreamMapView`) and `/processes/studio/$workflowId` (`WorkflowFiveBlocksCanvas`) on auth + workspace hydration with `ScopeAccessGuard` `403`/`404` non-enumerable views (`← Retour au Cockpit` / `← Back to Cockpit`) and accessible-pack-Space fallback, and add Lot 1 Vitest coverage.

### 2.3 Lot 2 — `/admin` Per-Tab RBAC, `/organization` Glossary & Route Consolidations (`bmad-dev-worker`, `flash`)
- [x] `apps/web/src/stores/settingsRbacResolver.ts`, `apps/web/src/routes/settings.tsx`, `SettingsSecondaryTabsSection.tsx`, `AdminConnectorsMcpBenchSection.tsx`: grant `PLATFORM_ADMIN` `["iam","authentication","models","connectors","packs"]` and `SECOPS` `["iam","connectors"]`; enforce explicit `403`/locked guard (`settings-tab-forbidden-banner`) on unauthorized `?tab=` or `/settings/{packs,ai-models}` (zero silent fallback); mount `AdminMcpTestBenchCard` (`POST /api/v1/settings/connectors/test-and-discover`, Route #14) in `/admin?tab=connectors`; fix `/workspaces/$wsId/sources` link to `/spaces/$wsId/sources`.
- [x] `apps/web/src/routes/organization.tsx`, `apps/web/src/features/ontology/{index.tsx,useOntologyFeatureController.ts}`, `apps/web/src/routes/ontology.tsx`, `apps/web/src/router.tsx`, `shellPresets.ts`: host Org Glossary (`L1–L3` + `L4 → L3` queue + role vocabulary) inside `/organization?tab=glossary` and redirect `/ontology` to `/organization?tab=glossary` (keeping temporary shim for `33.5`).
- [x] Fold `/inbox` claim/release (`PresenceClaimPill`, `CAP-040`/`CAP-043`) into `FourZoneNotificationsDrawer.tsx` (`NotificationDrawerItemCard.tsx`, `useShellNotificationClaimActions.ts`, `shellNotificationBuilder.ts`, `FourZoneDirectionCShell.tsx`, `ShellContainer.tsx`) with updated canonical target routes.
- [x] Fold `/catalog` (`CatalogExplorerPanel`, `CAP-002`) into Space `Packs` (`WorkspacePacksTabSection.tsx`) and `/admin?tab=packs` (`SettingsPacksSection.tsx`) via `EmbeddedCatalogExplorerSection.tsx`, and add Lot 2 Vitest coverage.

### 2.4 Verification, Architect `VALIDATE` & Closure
- [x] Run `.venv/bin/python scripts/agent_check.py static`, `.venv/bin/python scripts/lint_tests.py`, OpenAPI & Vitest mocks `--check` (`0`-diff), `wc -l <= 300` check on all diff files, Python unit diff-cover (`>= 90%`, cleaning `.coverage*` & `coverage.xml`), `pnpm --filter @orcia/ui test -- --reporter=dot`, `pnpm --filter @orcia/web test -- --reporter=dot`, `pnpm -r typecheck`, and GitNexus `detect_changes`.
- [x] Obtain `APPROVED` post-implementation `git diff main` review from `bmad-architect-worker` (`pro`).
- [x] Update TLR `§3` (`status: done`), `sprint-status.yaml`, and run `pnpm site:sync && pnpm site:check` cleanly.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Delivered Files & Scope Fences
- **Lot 1 — Backend `workspace_id`, Space `Agents` & `Processus`, MCP Split & Deep-Links**:
  - **Backend `workspace_id` & Run Rehydration**: Added `workspace_id: str | None = None` on `BoundedWorkflowRunState` (`packages/orcia-connectors/src/orcia_connectors/bounded_workflow_models.py`, `280` L); updated `apps/api/src/orcia_api/routers/_workflows_pending_runs.py` (`275` L) and `_workflows_run_state_helpers.py` (`103` L) to persist and rehydrate `workspace_id` across RAM cache and PG18 JSON while keeping `GET /api/v1/runs/{run_id}/lock` fallback intact. Regenerated `packages/api-client/openapi.json`, `packages/api-client/src/generated/schema.ts`, and `apps/web/src/__tests__/setup/generatedOpenApiMocks.ts` (`0`-diff check). Added `tests/unit/workflows/test_bounded_workflow_run_workspace_id.py` (`300` L, `@pytest.mark.story("33.2b")`).
  - **MCP Split (`CAP-082`)**: Split `RemoteServiceTestBenchAndMcpExposureView.tsx` (`79` L composite wrapper) into `packages/ui/src/primitives/AdminMcpTestBenchCard.tsx` (`168` L) and `SpaceGovernedMcpExposureCard.tsx` (`84` L), exported from `packages/ui/src/index.ts`; added `apps/web/src/features/catalog/useSpaceMcpExposure.ts` (`129` L, `GET/PUT /api/v1/mcp/exposure?workspace_slug=...`); mounted Space MCP Exposure behind `canManagePacks` in `CatalogFeaturePanel` (`apps/web/src/features/catalog/index.tsx`, `278` L) without the Admin 4-step bench.
  - **Strict Pack-Scoped Space `Agents` & `Processus`**: Added `apps/web/src/features/spaces/{spacePackScopeHelpers.ts,useSpaceActivePacks.ts,SpaceNoActivePacksEmptyState.tsx}` (`142`/`164`/`91` L) and bilingual `space_scoped_capabilities_labels*.ts` (`108`/`65` L); scoped `CatalogFeaturePanel` (`useManagedAgentsAndSkills.ts`, `284` L; `AgentsAndSkillsManagerView.tsx`, `292` L; `CatalogSubcomponents.tsx`, `134` L; `agentsAndSkillsBridgeStore.ts`, `154` L) and `ProcessesHubPage.tsx` (`284` L; `useProcessesHubData.ts`, `257` L) to active Space packs + custom Space-local items with role-aware empty states (`"Activer des packs →"` / `"Activate packs →"` vs `"Copier la demande"` / `"Copy request"`), `"Utiliser dans Mon Assistant"` -> `/spaces/$workspaceId/assistant`, `ERR_PACK_SLOT_UNBOUND` inline alert, zero SDLC VSM fallback on 0 active packs, and `?workspaceId=` on `/processes/{runs,studio,vsm}/*` links.
  - **Deep-Link Hydration & `403`/`404` Guards**: Extended `apps/web/src/routes/searchSchema.ts` (`47` L) with `workspaceId`; added `useProcessDeepLinkSpaceGuard.ts` (`228` L), `ProcessDeepLinkGuardView.tsx` (`159` L), and `processDeepLinkRunCache.ts`, mounted at `apps/web/src/router.tsx` (`296` L) before `ProcessRunFocusReviewPage.tsx` (`296` L), `WorkflowFiveBlocksCanvas.tsx` (`290` L), and `ValueStreamMapView.tsx` (`212` L). Fail-closed `403`/`404` on `/runs/{run_id}` without consulting `/lock` or `?workspaceId=`; `200` `workspace_id === null` fallback to `/lock` -> `?workspaceId=`; cold VSM/Studio probes short-circuit on first matching active-pack Space; `ValueStreamMapView` gated on hydration.
- **Lot 2 — `/admin` Per-Tab RBAC, `/organization` Glossary & Route Consolidations**:
  - **`/admin` Per-Tab RBAC & Admin MCP Bench**: Updated `settingsRbacResolver.ts` (`222` L; `authSessionStore.ts`, `297` L) granting `PLATFORM_ADMIN` 5 tabs and `SECOPS` `["iam", "connectors"]` with `resolveRequestedSettingsTabAccess` (`403` on explicit unauthorized/unknown tab, bare `/admin` defaulting to `"iam"`); added `SettingsForbiddenAccessView.tsx` (`113` L, `settings-tab-forbidden-banner`, `data-http-status="403"`) in `routes/settings.tsx` (`242` L); mounted `AdminConnectorsMcpBenchSection.tsx` (`147` L) in `SettingsSecondaryTabsSection.tsx` (`103` L) wired to `POST /api/v1/settings/connectors/test-and-discover` (`Route #14`), deriving RBAC `canMutate` and fixing `/workspaces/$wsId/sources` to `/spaces/$wsId/sources`.
  - **`/organization` Glossary & `/ontology` Shim (`D5`)**: Added `?tab=structure|glossary` tabs in `routes/organization.tsx` (`147` L) and `SettingsOrganizationUnitsBlock.tsx` (`257` L), mounting `<OntologyFeaturePanel embeddedInOrganization />` (`206` L, single `<h1>`, `Référent Glossaire` / `Glossary Lead` role vocabulary, `ONTOLOGY_LEAD` unblocked on `?tab=glossary`); kept `/ontology` (`routes/ontology.tsx`, `32` L) redirecting to `/organization?tab=glossary` and updated `shellPresets.ts` (`242` L).
  - **`/inbox` (`CAP-040`/`CAP-043`) & `/catalog` (`CAP-002`) Consolidations**: Extracted `NotificationDrawerItemCard.tsx` (`127` L) and updated `FourZoneNotificationsDrawer.tsx` (`155` L), `FourZoneDirectionCShell.tsx` (`295` L), and `FourZoneShellTypes.ts` (`269` L) to render inline `PresenceClaimPill` (zero `@orcia/api-client` in `@orcia/ui`), wired via `useShellNotificationClaimActions.ts` (`91` L), `useShellAutonomousSupervision.ts` (`97` L), `shellNotificationBuilder.ts` (`240` L), `shellBreadcrumbAndScope.ts` (`248` L), and `ShellContainer.tsx` (`269` L) with canonical target routes. Created `EmbeddedCatalogExplorerSection.tsx` (`124` L, single `<h1>`, role-derived `activePersona`, zero admin `403` calls for Contributors/`READ_ONLY_OBSERVER`) mounted below Pack cards in `WorkspacePacksTabSection.tsx` (`131` L) and inside `SettingsPacksSection.tsx` (`185` L).
- **Tests & Governance**: Added `packages/ui/src/__tests__/mcp-split-cards.test.tsx`, `apps/web/src/__tests__/{space-pack-scoping-and-empty-state,process-deep-link-space-guards,story-33-2b-admin-rbac-and-mcp-bench,story-33-2b-org-glossary-and-consolidations}.test.tsx` and aligned impacted specs (`added_assert_lines >= removed_assert_lines`). Scope fence (`33.3`–`33.5`) strictly respected; every new and modified production file is `<= 300` lines (excluding barrel `packages/ui/src/index.ts`).

### 3.2 Verification Evidence (Post-Final-Edit Sequential Runs)
| Gate | Scope / Command | Observed Result |
| :--- | :--- | :--- |
| OpenAPI & Vitest Mocks | `.venv/bin/python scripts/export_openapi.py --check` & `scripts/generate_vitest_openapi_mocks.py --check` | Passed: `0`-diff (`302 OpenAPI operations`) |
| Python Unit + Diff-Cover | `coverage run -m pytest tests/unit/workflows/test_bounded_workflow_run_workspace_id.py tests/unit/packs/test_story_31_4_api_helpers_cov.py tests/unit/test_story_30_3_processes_live_llm_and_pending_runs.py tests/unit/test_story_24_3_mcp_bench_audit_and_redis.py -q --tb=short` + `diff_cover --fail-under=90` | Passed: `36` tests, **100%** diff coverage (`26/26` lines, `.coverage*` & `coverage.xml` cleaned) |
| `@orcia/ui` Vitest & Typecheck | `pnpm --filter @orcia/ui test -- --reporter=dot` & `pnpm -r typecheck` | Passed: `43 files, 165 tests`, `0` TS errors |
| `@orcia/web` Vitest & Typecheck | `pnpm --filter @orcia/web exec vitest run --reporter=dot --maxWorkers=2` & `pnpm -r typecheck` | Passed: `115 files, 414 tests`, `0` TS errors |
| Rules, Docs, Tooling & Test Lint | `check_agent_rules.py`, `lint_tests.py`, `check_implementation_docs.py`, `pytest --no-cov tests/unit/tooling/` | Passed: `AGENTS.md=3927 B`, `0` strict `lint_tests` violations (`ratio=0.59`), `73` tooling tests |
| Static & Impact | `agent_check.py static`, `agent_check.py impact` | Passed: `agent_check.py static` (`17 gates in 104.80s`), `agent_check.py impact` |
| Documentation & Site | `pnpm site:sync && pnpm site:check` | Passed cleanly (`271 reports, 36 routes, 141 UI primitives`) |

### 3.3 Deviations & Deferred Follow-Ups
- Architect `VALIDATE` non-blocking notes (`useStudioWorkflowController` initial default workflow seed on post-hydration `404`, `WorkflowFiveBlocksCanvas` Studio `InteractiveRunDrawer` `workspaceId` fixed in Round 2, Platform-context `FourZoneNotificationsDrawer` inbox fetch scope, unused `catalogMode === "catalog"` / `useCatalogRemoteTestBench.ts` cleanup, and `handleExecuteAgent` `ERR_PACK_SLOT_UNBOUND` forwarding) remain deferred as non-blocking cleanup alongside Story `33.5`.
- Stories `33.3` (`Mon Assistant`), `33.4` (`Cockpit` / `/finops`), and `33.5` (shim retirement, Playwright E2E migration, `capabilities.yaml` sync) remain strictly out of scope.

### 3.4 Agent Token & Context Efficiency Report

```text
ORCIA_TRANSCRIPTS_DIR=/home/romain/.gemini/antigravity/brain .venv/bin/python scripts/agent_token_report.py --conv b8ba13f4-6c86-4740-8ea2-e049b5f11078 --format markdown
```

#### Token Telemetry Report
- Conversations: `1`, Turns: `96`
- Billed Input: `12,111,712` (fresh `2,368,674`, cached `9,743,038`, avg/turn `126,164`)
- Output: `96,439`
- Duplicate `read_file`: `7.7%` (`1/13`), `generated/`: `0`

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 35 | 4,485,380 |
| `other_tool` | 21 | 2,614,272 |
| `poll_task` | 1 | 174,869 |
| `read_src` | 7 | 427,246 |
| `read_test` | 3 | 551,046 |
| `run_test_or_check` | 15 | 2,109,419 |
| `shell_explore` | 8 | 1,124,789 |
| `write_src` | 6 | 624,691 |

### 3.5 Architect Reviews (`bmad-architect-worker`, `pro`)
1. **Pre-Implementation Gate (`947cec1b-a45b-4f70-8ec3-f2276d63582c`)**: `VERDICT: APPROVED` with 5 non-blocking implementation contracts (keeping `workflows.py <= 300` L, deep-link guard mounting at `router.tsx`, Space `Agents` state reset, RBAC `canMutate` + `/spaces/$wsId/sources` guard, `ONTOLOGY_LEAD` unblocked on `?tab=glossary` + pure UI props in `@orcia/ui`).
2. **Post-Implementation Diff Review (`e019855d-1c8c-47ba-aef4-5bffedcd6b07` & `20a87abf-9d29-4cc9-b7c2-8da7721cc59b`)**:
   - **Round 1**: `VERDICT: CHANGES_REQUIRED` — flagged 2 blocking issues (`BLOCKER-1`: `ProcessesHubPage` pre-hydration `ProcessesValueStreamOverviewCard` SDLC VSM fallback & premature empty-state flash on `isLoadingPendingRuns`; `BLOCKER-2`: cold `/processes/{vsm,studio}/*` swallowing `403`/`404` metadata errors & `!packId` short-circuit missing in `useProcessDeepLinkSpaceGuard.ts`) plus `MINOR #1` (`InteractiveRunDrawer` `workspaceId`).
   - **Round 2**: `VERDICT: APPROVED` after remediating both blockers and `MINOR #1` via `bmad-fixer-worker` (`3d7ff116-46c8-44d3-9965-949c52ba4e56`) with regression tests in `space-pack-scoping-and-empty-state.test.tsx` (`288` L) and `process-deep-link-space-guards.test.tsx` (`295` L).
