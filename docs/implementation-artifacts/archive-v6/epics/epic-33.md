# Epic 33: Space-Centric UX Redesign — Alternative A (`Stories 33.1`, `33.2a`, `33.2b`, `33.3`..`33.5`, `AD-14` A3)

**Goal:** Deliver the validated Space-Centric UX (Alternative A single contextual `240px`/`64px` sidebar, canonical `/spaces/$workspaceId/*` URL truth, two-phase soft pack activation, clean `Mon Assistant` full-height canvas, role-personalized `Cockpit` Decision Hub, and E2E/governance parity) across 6 atomic Strangler-Fig stories.
**ADs:** `AD-14` (Amendment A3), `AD-16`, `AD-17`, `AD-19`, `AD-21`, `AD-22`, `AD-24`, `AD-25`.
**Prototype Reference (read-only visual/interaction spec):** `/home/romain/antigravity/ORCIA/` (strictly forbidden to copy-paste `mockData.ts`, simulated timers, or monolithic views into ORCIA).
**Wave 0 Pre-Deliveries (Excluded):** `D10` confidentiality scrub (`4b3c46e2`), `WIP-UX-03d` `org-units` privacy (`7d350a17`), `WIP-UX-11` temp-password banner (`7d350a17`), `WIP-UX-12` Admin PII scrub & accostage layout (`7d350a17`), `D8` backend/Admin `supports_tools` + Gemini native REST (`7d350a17`), `ACTION_ITEM-32.4` Studio UUID guard (implemented in `7d350a17`; `0dc1aae4` logged open item).
**Execution Guardrails:** `< 60` turns/story; `<= 300` LOC/file; strict `fr`/`en` i18n parity (`apps/web/src/i18n/`); `@orcia/ui` primitives & `tokens*.css` CSS variables only (`AD-22`: zero `@radix-ui/*` or raw `#hex` in `apps/web`); real `@orcia/api-client` hooks + PG18 persistence.

---

### Story 33.1: Single Contextual `240px` Shell, `/spaces/$workspaceId/*` Routes, Redirect Shims & Minimal `+ Nouvel espace` Modal

**Lot:** 1 — Shell & URL Truth. **Dependencies:** Wave 0 (`7d350a17`). **Agent:** `bmad-dev-worker` (`flash`).
**Decisions / Findings:** `D1` (Alt A), `D2`, `WIP-UX-01..04`, `WIP-UX-16`. **CAPs:** `CAP-042`, `CAP-060`, `CAP-062`, `CAP-064`, `CAP-068`, `CAP-100`.
**Impacted Files:** `packages/ui/src/styles/tokens-{palette,shell}.css`, `packages/ui/src/primitives/{FourZoneSidebarRail,FourZoneShellTypes,OrciaDrawer (new),CommandPaletteModal,GuidanceDrawer}.tsx`, `apps/web/src/{router.tsx,components/ShellContainer.tsx,components/useShellContainerState.ts,components/shellBreadcrumbAndScope.ts,components/shellPresets.ts,features/workspaces/CreateWorkspaceModal.tsx (new; replaces CreateWorkspaceCard.tsx),i18n/locales/shell_and_search_labels*.ts}`.
**Bilingual Copy (`fr` / `en`):** `"Retour Plateforme"` / `"Back to Platform"`, `"Retour au Cockpit"` / `"Back to Cockpit"`, `"Plateforme"` / `"Platform"`, `"Mes Espaces"` / `"My Spaces"`, `"Mon espace personnel"` / `"My Personal Space"`, `"Nouvel espace"` / `"New space"`, `"Nom de l'espace"` / `"Space name"`, `"Équipe de facturation"` / `"Billing team"`, `"Mon Compte"` / `"My Account"` (preserved).

**Given** an authenticated user on any route
**When** navigating between Platform Context (`/cockpit`, `/organization`, `/finops`, `/admin`, `/help`; secondary `/login`, `/profile`, `/showcase`, `/bootstrap`, `/wizards`, `/activity` preserved) and Space Context (`/spaces/$workspaceId/{assistant,processes,reviews,deliverables,sources,agents,glossary,packs,settings}`)
**Then** a single `240px` sidebar transitions in-place (`[` collapses to `64px` icon rail outside inputs; `<768px` uses one `260px max-w-[85vw]` slide-over `OrciaDrawer` with zero horizontal overflow), Platform mode shows `ORCIA > <Screen>`, Space mode shows `← Retour Plateforme` + searchable `Space Switcher ⌄` (zero `"Tous mes espaces"` / `"scope-global"` option) + `TRAVAIL`/`CONFIGURATION` + sticky user footer, `⌘K` opens the space-scoped palette, `? Aide` toggles a `300px` right-side help drawer (preserving/migrating `four-zone-contextual-help-column` & `contextual-help-hybrid-panel`), `/spaces/$workspaceId/*` replaces `orcia.shell.active_scope_id.v1` as URL truth, and cold `F5` / direct navigation waits for auth + workspace hydration then probes a `ScopeAccessGuard`-protected endpoint to render non-enumerable `403` (`ScopeAccessDeniedError`) or `404` (`ResourceNotFoundError`) with `"← Retour au Cockpit"` (never silently redirecting or firing unguarded pre-hydration fetches).

**Given** legacy flat routes (`/assistant`, `/inbox`, `/processes`, `/agents`, `/catalog`, `/gates`, `/workspaces`, `/spaces`, `/workspaces/$wsId`, `/workspaces/$wsId/sources`, `/settings*`, `/configuration`)
**When** visited during Stories `33.1`–`33.4`
**Then** Strangler Fig redirect shims resolve flat Space routes via ephemeral session-only `lastVisitedWorkspaceId` (cleared on logout) → else first accessible Team Space → else `PRIVATE_USER` personal space (or `/admin`), and `+ Nouvel espace` creates `STANDARD` Team Spaces only (`name` + `owner_org_unit_id`, 0 active packs, drops `lifecycle_phase`, manual `Privé`, dead scope banner; `PRIVATE_USER` stays `1`/user auto-provisioned and `CONFIDENTIAL_RESTRICTED` stays hidden in UI until `ACTION_ITEM-28.1` item 4).

---

### Story 33.2a: Backend `D4` Soft Pack Activation, Space Core Views (`Sources`, `Livrables`, `Revues`, `Glossaire`, `Paramètres`, `Packs`) & Waiver Cleanup

**Lot:** 2a — Soft Pack Contract & Space Views. **Dependencies:** `33.1`. **Agent:** `bmad-dev-worker` (`flash`).
**Decisions / Findings:** `D4`, `D5`, `D9`, `WIP-UX-17..19`, `WIP-UX-21`. **CAPs:** `CAP-032`, `CAP-080`, `CAP-081`, `CAP-084`, `CAP-180`.
**Impacted Files:** `apps/api/src/orcia_api/{routers/workspace_packs.py,routers/_pack_readiness_preflight.py,schemas/_workspace_packs.py}`, `packages/orcia-core/src/orcia_core/packs/{workspace_packs_service.py,slot_guard.py,_internal/_sql_workspace_pack_mutations.py,_internal/_sql_workspace_pack_views.py}`, `packages/api-client/src/generated/`, `apps/web/src/features/{workspaces/*,gates/*}`, `packages/ui/src/primitives/WorkspaceFiveTabsPanels.tsx`, Story 31.4 unit/integration tests.
**Bilingual Copy (`fr` / `en`):** `"Sources à relier →"` / `"Connect sources →"`, `"Relier la source dans Sources →"` / `"Connect source in Sources →"`, `"Sources"`, `"Livrables"` / `"Deliverables"`, `"Revues"` / `"Reviews"`, `"Glossaire"` / `"Glossary"`, `"Proposer L4 → L3"` / `"Propose L4 → L3"`, `"Copier la demande"` / `"Copy request"`.

**Given** a workspace manager activating a Pack via `POST /api/v1/workspaces/{workspace_id}/packs/{slug}/activate` (no `PATCH` alias; slot binding stays `PUT /{slug}/slots`)
**When** declared datasource slots are unbound (`allow_unbound=True` default)
**Then** soft activation returns `HTTP 200` with `is_active=true`, `readiness_ok=false`, `missing_slots`, and structured `missing_datasource_slots` (`MissingDatasourceSlotItem { slot_id, connector_scheme, required, label }`), rendering `"Sources à relier →"` in `Packs`; plain `Mon Assistant` turns (`workflow_pack_id=None`) and unrelated ready packs are **never** blocked with `422` and unbound soft-activated packs are excluded from `run_lock_manifests` pinning, while `enforce_run_start_readiness` raises `422 ERR_PACK_SLOT_UNBOUND` strictly for the targeted unbound pack (rendered inline as `"Relier la source dans Sources →"`); and Story 31.4 activation-time `422` tests are aligned to `200` + `missing_datasource_slots` (`allow_unbound=False` tested separately; execution-time `422` assertions intact under `lint_tests.py`).

**Given** Space secondary views (`Sources`, `Livrables`, `Revues`, `Glossaire`, `Paramètres`)
**When** rendered inside `/spaces/$workspaceId/*`
**Then** `Revues` hosts Space-scoped gates (`AD-11` anti-rubber-stamping, `403 READ_ONLY_OBSERVER`); `Glossaire` shows `L1–L2` + team `L3` (omitted on `PRIVATE_USER`) + local `L4` with `L4 → L3` proposal; `Paramètres` on `PRIVATE_USER` renders a personal view (no team roster/billing, personal FinOps notice) and hides `CONFIDENTIAL_RESTRICTED` in `WorkspaceMembersAndSettingsTab.tsx`; and dummy `RULE_FRESHNESS_DRIFT` Waivers (`D9`) are hidden.

---

### Story 33.2b: Strict Pack-Scoped `Agents` & `Processus`, `/admin` Per-Tab RBAC, MCP Split, `/organization` Glossary & Route Consolidations

**Lot:** 2b — Scoped Capabilities & Relocated Surfaces. **Dependencies:** `33.2a`. **Agent:** `bmad-dev-worker` (`flash`).
**Decisions / Findings:** `D4`, `D5`, `WIP-UX-17`, `WIP-UX-21`, `AD-21` Route #14. **CAPs:** `CAP-002`, `CAP-010`, `CAP-040`, `CAP-043`, `CAP-055..056`, `CAP-058`, `CAP-082`, `CAP-083`, `CAP-090..092`, `CAP-140`, `CAP-150`.
**Impacted Files:** `apps/web/src/stores/settingsRbacResolver.ts`, `apps/web/src/routes/settings.tsx`, `apps/web/src/features/{catalog/*,processes/*,settings/*,organization/*,ontology/*,inbox/InboxNotificationsCenterView.tsx}`, `packages/ui/src/primitives/{RemoteServiceTestBenchAndMcpExposureView.tsx,FourZoneNotificationsDrawer.tsx}`, `packages/orcia-connectors/src/orcia_connectors/bounded_workflow_models.py`, `apps/api/src/orcia_api/routers/workflows.py`.
**Bilingual Copy (`fr` / `en`):** `"Activer des packs →"` / `"Activate packs →"`, `"Copier la demande"` / `"Copy request"`, `"Utiliser dans Mon Assistant"` / `"Use in My Assistant"`.

**Given** `/spaces/$workspaceId/agents`, `/spaces/$workspaceId/processes`, and `/processes/{vsm,studio,runs}/*` deep-links
**When** rendered
**Then** `Agents` and `Processus` filter strictly to activated Space packs with role-aware empty states (`"Activer des packs →"` vs `"Copier la demande"`); `RemoteServiceTestBenchAndMcpExposureView` is split so Space-scoped Governed MCP Exposure (`GET/PUT /api/v1/mcp/exposure?workspace_slug=...`, `CAP-082`) stays in Space `Agents` while Admin 4-Step MCP Test Bench moves to `/admin`; `/processes/runs/$runId` reads `workspace_id` on `BoundedWorkflowRunState` (fallback `GET /api/v1/runs/{run_id}/lock`), and pack-level `/processes/{vsm,studio}/*` accept `?workspaceId=` with accessible-pack-Space fallback + hydrated `403`/`404` guard (`ValueStreamMapView` gated on hydration).

**Given** `/admin`, `/organization`, `/inbox`, `/catalog`, and `/ontology`
**When** accessed
**Then** `settingsRbacResolver.ts` grants `PLATFORM_ADMIN` `["iam","authentication","models","connectors","packs"]` and `SECOPS` `["iam","connectors"]` (IAM + Enterprise Connectors + Admin MCP Test Bench), while unauthorized `?tab=` or `/settings/packs` / `/settings/ai-models` render an explicit `403`/locked guard (zero silent fallback); `Mon Organisation` hosts Org Glossary (`L1–L3` + `L4 → L3` queue + role vocabulary) with `/ontology` redirecting to `/organization?tab=glossary`; `/inbox` (`InboxNotificationsCenterView`, `CAP-040`/`CAP-043`) folds into `FourZoneNotificationsDrawer` + Space `Revues` + Cockpit; and `/catalog` (`CatalogExplorerPanel`, `CAP-002`) folds into Space `Sources`/`Packs` + `/admin`.

---

### Story 33.3: `Mon Assistant` Full-Height Canvas, Collapsible `Historique` Drawer, Inline Citations, Opt-In Drafts, Single Capability Pill & `WIP-UX-08`/`20` Fixes

**Lot:** 3 — Assistant Experience. **Dependencies:** `33.1`, `33.2a`. **Agent:** `bmad-dev-worker` (`flash`).
**Decisions / Findings:** `D3`, `D6`, `D8` (UI), `WIP-UX-05..09`, `WIP-UX-14..15`, `WIP-UX-20`. **CAPs:** `CAP-022`, `CAP-071..075`, `CAP-160`, `CAP-260`.
**Impacted Files:** `apps/web/src/features/inbox/{index.tsx,useInboxPanelController.ts,InboxActiveTraceAndTurns.tsx,InboxAuxiliaryPanels.tsx,assistantFoldersAndPrefsStore.ts}`, `packages/ui/src/primitives/{AssistantFoldersAndCollaborativeThreadView,AssistantUserQuestionBubble}.tsx`, `apps/web/src/i18n/locales/*assistant*.ts`.
**Bilingual Copy (`fr` / `en`):** `"Historique"` / `"History"`, `"Nouvelle conversation"` / `"New conversation"`, `"Poursuivre dans un Processus →"` / `"Continue in a Process →"`, `"Configurer dans Administration"` / `"Configure in Administration"`, `"Utiliser dans Mon Assistant"` / `"Use in My Assistant"`.

**Given** a user in `/spaces/$workspaceId/assistant`
**When** interacting with threads, prompts, and capability status
**Then** the canvas renders full-height chat with a `240px` collapsible `Historique` drawer listing flat space-scoped threads (zero tabs; Folder UI dropped per `D3` while PG18 `/folders` API stays intact; `useInboxPanelController.ts` explicitly bypasses/clears `orcia.assistant_active_folder_id.v1` so threads never bind to hidden stale folders); assistant replies appear once inside the bubble (eliminating the 3x raw-Markdown wall and unrequested `"Brouillon de Document"` card) with collapsible inline citations only when non-empty and `"Poursuivre dans un Processus →"` as an opt-in footer action; a single calm capability pill reflects `activeModelName`, `supports_tools`, and embeddings status with Admin CTA (`Configurer dans Administration`) or `"Copier la demande"`; `+ Nouvelle conversation` resets local/submitted/stopped state even when `activeConversationId === null` (`WIP-UX-08`); workspace switches clear stale keys (`WIP-UX-05`); and `"Utiliser dans Mon Assistant"` starts a fresh `@slug ` thread while preserving prompt text on backend error (`WIP-UX-20`).

---

### Story 33.4: `Cockpit` Role-Personalized Decision Hub, Cross-Role Prerequisite (`blockedByProfile`), `24h / 7j` Activity Feed & Retire Quick Access / Inline Launch

**Lot:** 4 — Decision Hub & FinOps Alignment. **Dependencies:** `33.1`, `33.2a`, `33.2b`. **Agent:** `bmad-dev-worker` (`flash`).
**Decisions / Findings:** `D7`, `WIP-UX-12` (UX), `WIP-UX-13`. **CAPs:** `CAP-040`, `CAP-041`, `CAP-061`, `CAP-063`, `CAP-067`, `CAP-200`, `CAP-203`.
**Impacted Files:** `apps/api/src/orcia_api/{routers/bootstrap_accostage.py,schemas/bootstrap.py,routers/workflows.py,schemas/process_studio_v2.py}`, `packages/orcia-core/src/orcia_core/bootstrap/`, `packages/api-client/src/generated/`, `apps/web/src/features/cockpit/{index.tsx,CockpitRunsSection.tsx}`, `packages/ui/src/primitives/CockpitOrientationCards.tsx`, `apps/web/src/features/finops/`.
**Bilingual Copy (`fr` / `en`):** `"Aucune décision ni revue en attente — tout est à jour"` / `"No pending decisions or reviews — you're all caught up"`, `"En attente d'un Administrateur de plateforme : indexation documentaire"` / `"Waiting on a Platform Administrator: document indexing"`, `"Activité récente & Exécutions"` / `"Recent activity & runs"`.

**Given** a Platform Admin, Team Lead, or Contributor opening `/cockpit`
**When** the Cockpit Decision Hub loads from `@orcia/api-client`
**Then** the onboarding card (`bootstrap_accostage.py` / `schemas/bootstrap.py`) displays strictly role-scoped steps (dismissible per role, hidden once complete unless `blocked_by_profile` is active) plus a neutral `blocked_by_profile` prerequisite row with `"Copier la demande"` and zero Admin PII; pending review cards deep-link directly to `/spaces/$workspaceId/reviews` (with calm empty state when 0 pending); the activity feed (`workflows.py` `/api/v1/workflows/v2/runs`) provides a server-backed `24h / 7j` toggle linking runs to `/spaces/$workspaceId/processes`; `CockpitOrientationCards` Quick Access and inline `cockpit-launch-run-form` are retired; and `/finops` explicitly displays the personal-space budget exclusion notice.

---

### Story 33.5: E2E & Governance Reconciliation, Mobile/RGAA Verification, `capabilities.yaml` Sync & Legacy Flat-Route Shim Retirement

**Lot:** 5 — Verification & Cleanup. **Dependencies:** `33.1`–`33.4`. **Agent:** `bmad-dev-worker` (`flash`).
**Decisions / Findings:** `AD-14` A3, `AD-17`, `CAP-042` remediation (`ACTION_ITEM-23.6` mobile re-verification). **CAPs:** All `CAP-*` in matrix below (`CAP-042` target `runtime`).
**Impacted Files:** `apps/web/src/router.tsx`, `apps/web/e2e/*.spec.ts`, `docs/product/capabilities.yaml`, generated site catalog (`pnpm site:sync`).

**Given** all Space-Centric views (`33.1`–`33.4`) implemented and wired to PG18
**When** retiring temporary shims (`/assistant`, `/inbox`, `/processes`, `/agents`, `/catalog`, `/gates`, `/workspaces`, `/spaces`, `/workspaces/$wsId`, `/workspaces/$wsId/sources`, `/ontology`, `/settings`, `/settings/packs`, `/settings/ai-models`, `/configuration`) and migrating Playwright specs
**Then** all Desktop (`1440×900`) and Mobile Companion (`390×844`, `05-mobile-companion-and-rgaa.spec.ts` zero horizontal overflow + RGAA) specs pass against real PG18/Redis/SeaweedFS without weakening assertions (`scripts/lint_tests.py` `[removed-assert]` = `0`, HelpDrawer selectors preserved/migrated), `docs/product/capabilities.yaml` (`surfaces`, `tests`, `CAP-002`/`040`/`042`/`043`/`082`) and `infra/scripts/uj_e2e_coverage.py` reconcile cleanly, and `pnpm site:sync && pnpm site:check` + `agent_check.py full` exit `0`.

---

## Prototype-to-ORCIA Mapping Table

*(Do NOT copy `src/data/mockData.ts`, `setInterval` streams, or raw `#hex` utilities; translate every token into `@orcia/ui` CSS variables and every handler into `@orcia/api-client` mutations.)*

| Prototype File (`/home/romain/antigravity/ORCIA/src/...`) | ORCIA Target (`packages/ui/`, `apps/web/`, `apps/api/`) | Story |
| :--- | :--- | :--- |
| `index.css`, `types.ts` (`AppRoute`, `PlatformSection`, `SpaceSection`) | `packages/ui/src/styles/tokens-{palette,shell}.css`, `primitives/FourZoneShellTypes.ts`, `apps/web/src/{router.tsx,components/shellPresets.ts}` | `33.1` |
| `App.tsx`, `TopBar.tsx`, `Sidebar.tsx`, `CommandPalette.tsx`, `HelpDrawer.tsx` | `apps/web/src/components/{ShellContainer,useShellContainerState,shellBreadcrumbAndScope}.ts*`, `packages/ui/src/primitives/{FourZoneTopHeaderSection,FourZoneSidebarRail,OrciaDrawer,CommandPaletteModal,GuidanceDrawer}.tsx` | `33.1` |
| `NewSpaceModal.tsx`, `Toast.tsx` | `apps/web/src/features/workspaces/CreateWorkspaceModal.tsx` (`POST /api/v1/workspaces`), `@orcia/ui` toast/alert primitives | `33.1` |
| `views/PacksView.tsx` (`Sources à relier →`) | `apps/web/src/features/workspaces/WorkspacePacksTabSection.tsx` + `routers/workspace_packs.py` + `orcia_core/packs/` | `33.2a` |
| `views/SpaceSecondaryViews.tsx` (`Sources`, `Reviews`, `Deliverables`, `Glossary`, `Settings`) | `apps/web/src/features/{workspaces/*,gates/*}` + `WorkspaceFiveTabsPanels.tsx` (waivers hidden) | `33.2a` |
| `views/AgentsView.tsx`, `views/ProcessesView.tsx` | `apps/web/src/features/{catalog/index.tsx,processes/*}`, `RemoteServiceTestBenchAndMcpExposureView.tsx` (MCP Exposure in Space `Agents`), `workflows.py` | `33.2b`, `33.3` |
| `views/PlatformViews.tsx` (`OrganizationView`, `FinOpsView`, `AdminView`, `HelpPlatformView`) | `apps/web/src/features/{organization/*,finops/*,settings/*,help/*}`, `settingsRbacResolver.ts` (`PLATFORM_ADMIN`/`SECOPS` per-tab RBAC) | `33.2b`, `33.4` |
| `views/AssistantView.tsx` (`Historique` drawer, inline citations, opt-in draft, 1 pill) | `apps/web/src/features/inbox/{index,useInboxPanelController,InboxActiveTraceAndTurns}.tsx` + SSE turns | `33.3` |
| `views/CockpitView.tsx` (role onboarding, `blockedByProfile`, reviews, `24h/7j`) | `apps/web/src/features/cockpit/{index,CockpitRunsSection}.tsx` + `routers/{bootstrap_accostage,workflows}.py` + `schemas/{bootstrap,process_studio_v2}.py` | `33.4` |

---

## Impacted Capabilities & E2E Specs Matrix

*(Story `33.5` reconciles all modified `tests:` / `surfaces:` in `docs/product/capabilities.yaml`; any E2E edit must respect `scripts/lint_tests.py` zero net `[removed-assert]` reduction.)*

| Story | Impacted `CAP-*` IDs (`capabilities-index.md`) | Impacted E2E Specs (`apps/web/e2e/*.spec.ts`) |
| :--- | :--- | :--- |
| `33.1` | `CAP-042`, `CAP-060`, `CAP-062`, `CAP-064`, `CAP-068`, `CAP-100` | `shell.spec.ts`, `05-mobile-companion-and-rgaa.spec.ts`, `07-spaces-org-and-workspace-persistence.spec.ts`, `10-command-palette-search.spec.ts`, `11-screens-smoke-without-server-errors.spec.ts`, `29-epic-29-canonical-headers-bilingual.spec.ts` |
| `33.2a` | `CAP-032`, `CAP-080`, `CAP-081`, `CAP-084`, `CAP-180` | `06-gates-review-and-anti-rubber-stamping.spec.ts`, `17-workspace-sources-codegraph-dna-and-ontology.spec.ts` |
| `33.2b` | `CAP-002`, `CAP-010`, `CAP-040`, `CAP-043`, `CAP-055..056`, `CAP-058`, `CAP-082`, `CAP-083`, `CAP-090..092`, `CAP-140`, `CAP-150` | `08-agents-skills-persistence.spec.ts`, `09-pack-builder-and-contextual-help.spec.ts`, `15-organization-iam-secops-inbox-and-observer.spec.ts`, `18-catalog-packs-wizards-and-mcp-bench.spec.ts`, `30-epic-30-ux-hardening-and-lifecycle.spec.ts`, `31-epic-31-declarative-apm-packs-roundtrip.spec.ts` |
| `33.3` | `CAP-022`, `CAP-071..075`, `CAP-160`, `CAP-260` | `02-assistant-streaming-and-folders.spec.ts`, `12-epic16-reflexive-trace-and-line-inspector.spec.ts`, `21-assistant-citations-v5-audit-help-showcase.spec.ts`, `22-assistant-tool-loop-approval-and-reattach.spec.ts` |
| `33.4` | `CAP-040`, `CAP-041`, `CAP-061`, `CAP-063`, `CAP-067`, `CAP-200`, `CAP-203` | `04-multi-actor-claim-sse.spec.ts`, `12-finops-and-audit-provenance.spec.ts`, `14-auth-2fa-account-and-profile.spec.ts`, `19-orchestration-whatif-replay-and-gates.spec.ts` |
| `33.5` | All above + `CAP-042` (`failed_e2e` → `runtime`), `CAP-100` | Full Desktop (`1440×900`) & Mobile (`390×844`) reconciliation + `23-bilingual-fr-en-i18n-and-rfc9457.spec.ts` |
