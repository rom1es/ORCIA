## Epic 22: PostgreSQL 18 Truth E2E Remediation, Portals & Direction C Shell, Jargon Purge, CI Guards, Fail-Closed Hardening, Full Campaign & Epic 23 Initialization (`Stories 22.1`..`22.10` + `22.8a`)

Orderly and definitively resolve the **`34` workstreams from the Sally × Winston cross-audit (`REM-01` .. `REM-34`)** and the **`47` failing or timed-out E2E scenarios (`14 / 24` specs)** identified at the end of the Epic 21 campaign, in order to eliminate every RAM memory silo ("Dual-Stack"), restore Direction C compliance (`8` menus, Mobile Companion `< 768px`, dynamic contextual help free of jargon or fake examples, Cockpit `<= 3` blocks), lock down non-regression via `5` automated CI guards + `4` anti-false-positive locks + `100%` PostgreSQL 18 `SELECT` assertions across the `55` E2E `test(...)` blocks with removal of `ORCIA_E2E_SEED_FIXTURES` and cold PG18 readback (`22.8`), harden `vitest.setup.ts` *Fail-Closed*, validate the `create_app()` Composition Root without `dependency_overrides` or manual `app.state.*` and enable the full `5`-layer GitHub Actions CI (`22.8a`), run the full `e2e-campaign-epic-22` campaign with final PNG captures, factual summary, **Sally × Winston** cross-audit, and honest update of `capabilities.yaml` (`22.9`), then produce individual Tech Lead reports, the global remediation plan, and complete initialization of **Epic 23** to address any remaining issues or improvements (`22.10`).

> **Master reference:** `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md` — each Story has its individual pre-implementation Tech Lead report in `docs/implementation-artifacts/tech-lead-reports/22-1-*` .. `22-10-*` (including `22-8a-*` and the root-cause analysis report `2026-11-18-rca-epic-21-enrichissement-22-8-et-story-22-8a-tech-lead-report.md`).

### Story 22.1: Workspace UUIDv7 Identity Foundation, `PLATFORM_ADMIN` Permissions & End of `marc` Degraded Mode / PG Bypass (`REM-01`, `REM-02`, `REM-07`)

As a Platform Administrator, Team Lead & Developer (`Karim`, `Marc`, `Amelia`),
I want to unify workspace identity on the real `UUIDv7` returned by PostgreSQL 18 with exact `slug` propagation, fix `MatrixPermissionEvaluator` evaluation so that a `PLATFORM_ADMIN` is not wrongly downgraded to `READ_ONLY_OBSERVER` (`HTTP 403`) on newly created `STANDARD` spaces, and purge the hardcoded `"marc"` identity as well as the `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` flag,
So that every space creation, source attachment, Gate evaluation, or reflexive execution persists in PostgreSQL 18 under its canonical ID without ever receiving false `403`/`404` rejections or masking errors (`FR-3`, `FR-21`, `FR-23`, `FR-28`, `AD-1`, `AD-6`, `AD-19`, `UJ-5`, `UJ-6`, `UJ-9`, `UJ-14`, `UJ-17`, `UJ-18`).

**Dependencies:** Wave 0 (priority cross-cutting foundation). Precedes Stories `22.3`, `22.4`, `22.5`.
**REM covered:** `REM-01`, `REM-02`, `REM-07`.
**Anchored CAPs (`failed_e2e`):** `CAP-011`, `CAP-022`, `CAP-050`, `CAP-067`, `CAP-072`, `CAP-076`, `CAP-080`, `CAP-180`.
**Impacted files:** `apps/web/src/components/platformSetupStore.tsx`, `apps/web/src/features/cockpit/*`, `packages/orcia-core/src/orcia_core/permissions/evaluator.py`, `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_platform_setup_relational_sync.py`, `apps/api/src/orcia_api/routers/*`, `apps/api/src/orcia_api/dependencies/portal_and_assistant.py`.

**Acceptance Criteria:**

**Given** a user creating a BU, a team, and a space (e.g., `slug: 'espace-e2e-compta'`) from the UI or API
**When** `POST /api/v1/workspaces` and `platformSetupStore.createWorkspace` execute
**Then** no synthetic ID `"ws-1"` / `"ws-${len+1}"` or `.catch(() => undefined)` is used: the API returns the PostgreSQL 18 `UUIDv7` and persists exact `input.slug` in `workspaces` (`SELECT id, slug FROM workspaces` finds the space after `F5`), and attaching a `SOURCE_CODE` source (`/api/v1/workspaces/{uuid}/datasources`) persists in `workspace_datasources` with no `404` or `ws-\d+` workaround.

**Given** a `PLATFORM_ADMIN` acting on a newly created `STANDARD` space (without `X-Orcia-Access-Mode: READ_ONLY_OBSERVER` header)
**When** they call `POST /api/v1/gates/deterministic/evaluate` or `POST /api/v1/executions/reflexive`
**Then** an owner `WorkspaceMembershipEntity` is recorded for the creator/admin on the real PG18 UUID, `MatrixPermissionEvaluator.resolve_workspace_access` maintains authorized contributor/admin access (only applying `READ_ONLY_OBSERVER` on `CONFIDENTIAL_RESTRICTED` without delegation or on explicit header), and requests succeed (`HTTP 200`/`201`) while preserving `403 ERR_OBSERVER_MODE_READ_ONLY` for a genuine observer.

**Given** the Cockpit, Composition Root, and FastAPI routers
**When** the application starts outside unit test harnesses
**Then** `CockpitHumanLedGovernanceSection` and `cockpit/index.tsx` exclusively use the JWT session identity from `useAuthSessionStore` (`0` occurrences of `"marc"`), `get_accostage_service` reads `orcia_env`/`bootstrap_token` from injected settings, and `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` is completely removed from routers (fail-fast `HTTP 503` if PG18 is absent).

---

### Story 22.2: `OrciaDialog` Modal Portals, Tailwind v4 Compilation, `display: none` Purge, `/catalog`/`/agents`/`/help` Decoupling, Invite Button & `data-testid`/Contract Alignment (`REM-03`, `REM-04`, `REM-05`, `REM-06`, `REM-16`, `REM-24`, `REM-25`)

As a User, Administrator & QA (`Karim`, `Alice`, `Sally`),
I want to unify 100% of modals behind `<OrciaDialog>` (`DialogPrimitive.Portal`) with compiled Tailwind CSS v4 and sticky footer, purge the `4` `style={{ display: "none" }}` wrappers, decouple `/catalog`, `/agents`, and `/help`, explicitly expose the invite button on `/organization`, and align `data-testid` attributes and the `plaintext_value` payload,
So that no modal is clipped by Zone 4 or the bottom screen edge, no duplicate DOM or hidden panel blocks user journeys, and UI/API contracts are strictly aligned (`FR-1`, `FR-20`, `FR-21`, `FR-31`, `FR-32`, `FR-34`, `FR-35`, `AD-22`, `UJ-5`, `UJ-9`, `UJ-13`..`UJ-20`).

**Dependencies:** Wave 0. Complementary to `Story 22.1`.
**REM covered:** `REM-03`, `REM-04`, `REM-05`, `REM-06`, `REM-16`, `REM-24`, `REM-25`.
**Anchored CAPs (`failed_e2e`):** `CAP-001`, `CAP-002`, `CAP-010`, `CAP-041`, `CAP-051`, `CAP-052`, `CAP-053`, `CAP-054`, `CAP-058`, `CAP-063`, `CAP-064`, `CAP-066`, `CAP-069`, `CAP-081`, `CAP-082`, `CAP-084`, `CAP-092`, `CAP-140`, `CAP-190`, `CAP-200`, `CAP-203`.
**Impacted files:** `apps/web/vite.config.ts`, `packages/ui/src/styles/tokens.css`, `packages/ui/src/primitives/{RadixDesignSystemPrimitives,UserSettingsModalDialog,AiModelConfigModal,FourZoneSidebarRail}.tsx`, `apps/web/src/router.tsx`, `apps/web/src/components/{ShellContainer,SettingsOrganizationUnitsBlock}.tsx`, `apps/web/src/features/{catalog,workspaces,inbox}/index.tsx`, `apps/web/src/routes/{help,settingsAiModelsPresets}.ts*`, `WorkflowStudioHeaderBar.tsx`, `apps/web/e2e/20-process-studio-v2-finops-and-log-sink.spec.ts`.

**Acceptance Criteria:**

**Given** `apps/web/vite.config.ts` and `packages/ui`
**When** any modal (`UserSettingsModalDialog`, `FirstBootAdminSetupModal`, `AiModelConfigModal`, `UpstreamChallengeRewindModal`) opens on Desktop `1440×900` or Mobile `390×844`
**Then** `@tailwindcss/vite` compiles utility classes (`@source "../../packages/ui/src"`), tokens `--z-overlay: 1000` / `--z-dialog: 1010` apply, the modal mounts via `OrciaDialog` (`DialogPrimitive.Portal` into `document.body`) above Zone 4 (`four-zone-contextual-help-column`), its body scrolls within `max-height: min(90vh, 760px)` with a visible sticky footer (`Cancel` / `Save`), and `AiModelConfigModal` shows no API key error prior to input/submission.

**Given** the `/catalog`, `/agents`, `/spaces`, `/workspaces/$wsId`, and `/help` views
**When** the user navigates to each of these routes
**Then** the `4` `style={{ display: "none" }}` wrappers (`features/catalog`, `features/workspaces`, `InboxAuxiliaryPanels`, `FourZoneSidebarRail`) are removed; `/catalog` renders visible `CatalogExplorerPanel` (`catalog-explorer-panel`); the `/agents` MCP tab mounts **only one** instance of `RemoteServiceTestBenchAndMcpExposureView`; `/workspaces/$wsId` renders visible `DnaStarlarkCompilerAndGlossaryLifecycleView` in its tab and persists waivers (`workspace_exception_waivers`) in PG18; and `/help` hides `<ShellContextualHelpColumn>` in Zone 4 (`1` single `contextual-help-hybrid-panel` instance), opens `help-accordion-steps-content` on mobile, and applies `pl-5` on bullet lists.

**Given** the `/organization` screen, AI Models modal, Studio V2, and test `20-process-studio` #2
**When** the user or test accesses these controls
**Then** `open-invite-org-user-modal-btn` is always rendered on `/organization` (root invite allowed or explicit state), `settingsAiModelsPresets.ts` exposes `llm-provider-preset-ollama`, `WorkflowStudioHeaderBar.tsx` exposes `studio-view-mode-whatif` (with distinct labels), and `20-process-studio` #2 sends `SecretInputPayload.plaintext_value` compliant with the OpenAPI contract (`HTTP 201`).

---

### Story 22.3: PG18 Persistence for Assistant (`assistant_folders`), Notifications (`task_notifications`, `/inbox`, SSE) & Permission Broker (`permission_broker_tickets`, `git://*` Fallback) (`REM-08`, `REM-10`, `REM-13`)

As a User, Team Collaborator & Developer (`Nadia`, `Lucas`, `Marc`),
I want to persist collaborative folders of My Assistant in PostgreSQL 18 (without leaking internal prompt `[LAYER_5_*]`), team notifications + resource leases (`task_notifications`, `resource_leases`) coupled with SSE `< 500 ms` on `/inbox`, and Permission Broker tickets (`permission_broker_tickets`) with base fallback policy for `git://*`,
So that folder creation, multi-actor claiming, and access interception survive API restart and `F5` (`FR-2`, `FR-22`, `FR-33`, `AD-1`, `AD-4`, `AD-6`, `NFR-PERF-2`, `NFR-REL-1`, `UJ-4`, `UJ-7`, `UJ-14`, `UJ-17`).

**Dependencies:** Depends on `Story 22.1` and `Story 22.2`.
**REM covered:** `REM-08`, `REM-10`, `REM-13`.
**Anchored CAPs (`failed_e2e`):** `CAP-003`, `CAP-040`, `CAP-043`, `CAP-070`, `CAP-071`, `CAP-073`, `CAP-074`, `CAP-075`.
**Impacted files:** `packages/orcia-core/src/orcia_core/orchestration/{assistant_folders_and_sharing,_internal/sql_assistant_folders,_internal/sql_task_notifications}.py`, `packages/orcia-core/src/orcia_core/permissions/{broker,seeds,_internal/sql_permission_broker}.py`, `apps/api/src/orcia_api/dependencies/{core_and_lifespan,portal_and_assistant}.py`, `apps/api/src/orcia_api/routers/{assistant_workspace_folders,inbox_and_leases,permission_broker}.py`.

**Acceptance Criteria:**

**Given** a user creating a folder or pinned note in `/assistant`
**When** `POST /api/v1/assistant/folders` runs, followed by an API restart and browser `F5`
**Then** the SQLAlchemy Asyncio adapter writes and reads back in `assistant_folders`, `assistant_threads`, and `assistant_folder_shares` (PG18 `SELECT` finds the folder), and the `[LAYER_5_FOLDER_CONTINUITY ...]` tag stays confined to internal `AssistantHarness` assembly without ever appearing in `pinned_notes` or the UI.

**Given** two actors `A` and `B` on `/inbox` or `POST /api/v1/tasks/{id}/claim`
**When** `A` claims a team notification and then `B` attempts the same action
**Then** `SqlTaskNotificationRepository` and `SqlResourceLeaseRepository` persist `CLAIMED` state in `task_notifications` and `resource_leases` in PG18 while maintaining the Redis `SET NX` lock and `< 500 ms` SSE broadcast, `B` receives `HTTP 409`, and `/inbox` displays the real inbox without erroneous redirection to `/assistant`.

**Given** a denied or tested access via `POST /api/v1/permissions/broker/check-access` with `target_uri: "git://gitlab.internal/platform/infra-core"`
**When** `PermissionBrokerService` evaluates the request
**Then** the configurable fallback policy (`git://*`, `jira://*`, `confluence://*`) or `workspace_datasources` record resolves (`HTTP 200`, zero `404`), a ticket is persisted in `permission_broker_tickets` (PG18 `SELECT` `>= 1` row), and the UI displays the amber procedure card (`UX-DR11`) with Jira link and replay action.

---

### Story 22.4: PG18 Persistence for Orchestration (`dbos_uow`, `human_anchor_signatures`, `upstream_challenges`, `run_lock_manifests`), Gates (`gate_evaluations`, `chunk_approvals`) & `KILL_SWITCH_STOPPED` Guard (`REM-09`, `REM-11`, `REM-12`)

As a Tech Lead, Architect, Reviewer & Supervisor (`Yanis`, `Antoine`, `Claire`, `Sophie`),
I want to initialize `app.state.dbos_uow` and persist in PostgreSQL 18 human anchors (`human_anchor_signatures`), upstream challenges (`upstream_challenges`), version locks (`run_lock_manifests`), Gate evaluations (`gate_evaluations`, `chunk_approvals`), mount `<UpstreamChallengeRewindModal>` with strict separation `/gates` vs `/processes`, and protect `KILL_SWITCH_STOPPED` in `_sql_autonomous_rollback.py`,
So that every durable orchestration cycle, What-If contestation, chunked validation, and emergency stop survives API restart and `F5` with full SQL traceability (`FR-4`..`FR-7`, `FR-14`..`FR-19`, `FR-29`, `AD-2`, `AD-3`, `AD-7`, `AD-11`, `AD-18`, `UJ-1`..`UJ-3`, `UJ-5`, `UJ-6`, `UJ-11`, `UJ-12`).

**Dependencies:** Depends on `Story 22.1` and `Story 22.2`.
**REM covered:** `REM-09`, `REM-11`, `REM-12`.
**Anchored CAPs (`failed_e2e`):** `CAP-020`, `CAP-021`, `CAP-023`, `CAP-024`, `CAP-030`, `CAP-031`, `CAP-032`, `CAP-033`, `CAP-201`.
**Impacted files:** `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`, `apps/api/src/orcia_api/routers/{orchestration,blackboard_and_engine,challenge_and_replay,gates,human_gates}.py`, `packages/orcia-core/src/orcia_core/orchestration/_internal/{sql_repository,_sql_autonomous_rollback}.py`, `packages/orcia-core/src/orcia_core/gates/_internal/sql_gate_repository.py`, `apps/web/src/features/{cockpit,gates}/*`.

**Acceptance Criteria:**

**Given** a run instantiated from the Cockpit, signed on a violet anchor (`>= 30` chars), and contested via `<UpstreamChallengeRewindModal>`
**When** mutations `POST /anchors/sign`, `POST /challenges`, and `POST /replay` run and the page is reloaded (`F5`)
**Then** `app.state.dbos_uow` is initialized in `core_and_lifespan.py`, `human_anchor_signatures`, `run_lock_manifests`, `workflow_runs`, `step_executions`, `blackboard_snapshots` (append-only `ACTIVE`/`SUPERSEDED`), and `upstream_challenges` hold the persisted PG18 rows, `get_orchestration_state` reads back from PG18, and `UpstreamChallengeRewindModal` is mounted and interactive (`upstream-challenge-reason-input` visible).

**Given** a Deterministic, Agentic, or Human Gate opened on `/gates`
**When** the reviewer inspects the 4-block Briefing, approves sections by chunking (`chunk_approvals`) under the `< 15 s` control, or triggers the Jira Staged action and refreshes (`F5`)
**Then** `/gates` displays the dedicated Gates view (without stacking `My Processes` or its permanent form), and `SqlGateEvaluationRepository` persists evaluations and approvals into `gate_evaluations` and `chunk_approvals` in PG18.

**Given** an autonomous run emergency-stopped (`KILL_SWITCH_STOPPED`) and a second run audited post-hoc (`invalidate-and-restore`)
**When** `restore_help_article_and_rollback_run_sql` (`_sql_autonomous_rollback.py`) runs
**Then** the clause `AND status <> 'KILL_SWITCH_STOPPED'` prevents overwriting a kill-switched run, and `SELECT status FROM workflow_runs WHERE status = 'KILL_SWITCH_STOPPED'` after `F5` still finds the stopped row.

---

### Story 22.5: PG18 Persistence for Declarative Packs (`declarative_pack_bundles`) & Durable Wizard Journeys (`wizard_sessions`) (`REM-14`, `REM-15`)

As a Platform Administrator & Pack Designer (`Karim`, `Marc`),
I want to sync YAML manifests into `declarative_pack_bundles` on startup and export in `packs.py`, and fully wire `/wizards` (`DurableOnboardingWizardService` + `routes/wizards.tsx` via `@orcia/api-client`) to `wizard_sessions` while removing triple numbering and `sdlc_tech_lead`,
So that declarative pack bundles and wizard progress survive restart and `F5` with clean above-the-fold ergonomics (`FR-11`, `FR-28`, `FR-31`, `FR-34`, `FR-35`, `AD-1`, `AD-20`, `NFR-REL-1`, `UJ-19`).

**Dependencies:** Depends on `Story 22.1` and `Story 22.2`.
**REM covered:** `REM-14`, `REM-15`.
**Anchored CAPs (`failed_e2e`):** `CAP-055`, `CAP-056`, `CAP-057`, `CAP-150`.
**Impacted files:** `packages/orcia-core/src/orcia_core/bootstrap/{durable_wizards,_internal/sql_wizard_sessions,_internal/sql_declarative_packs}.py`, `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`, `apps/api/src/orcia_api/routers/{packs,studio_and_wizards}.py`, `apps/web/src/routes/wizards.tsx`, `packages/ui/src/primitives/DurableWizardRunnerView.tsx`.

**Acceptance Criteria:**

**Given** FastAPI server startup and the `/settings/packs` page
**When** `packs/<domain>/pack.yaml` packs are loaded or exported as ZIP (`packs.py`)
**Then** an idempotent upsert (`INSERT ... ON CONFLICT DO UPDATE`) persists bundles and `SHA-256` fingerprints into `declarative_pack_bundles` (`SELECT COUNT(*) FROM declarative_pack_bundles >= 1` after `F5`).

**Given** a user opening `/wizards` and stepping forward/backward through a guided journey to completion
**When** they interact with the steps and reload the page (`F5`)
**Then** `routes/wizards.tsx` calls `@orcia/api-client` (`GET`/`POST /api/v1/wizards/*`) with no purely local `useState` state, `DurableOnboardingWizardService` reads/writes in PG18 `wizard_sessions`, `wizard-completed-badge` renders after `F5`, the raw identifier `sdlc_tech_lead` is replaced by its translated business label, triple numbering `1. #1/5 1.` is removed, and the active step appears above the fold.

---

### Story 22.6: Direction C `8`-Entry Shell, Mobile Companion `< 768px`, Per-Route Dynamic Contextual Help (`docs/help/`) & Cockpit `<= 3` Blocks (`REM-17`, `REM-18`, `REM-19`, `REM-20`, `REM-21`)

As a Desktop & Mobile Companion User (`Claire`, `Nadia`, `Marc`, `Sally`),
I want to align the shell with the `8` entries in `DESIGN.md` with Stacked Dual Switcher + Breadcrumb and exact active state, wire `MobileCompanionView` (`< 768px`) with a `3`-tab bottom bar + visible SSE response and end false positives from `overflow-x: hidden`, serve dynamic per-route contextual help free of `Chef1`/`aqwZSX`, and trim the Cockpit to `<= 3` blocks rehydrated from PG18 without `"LOCK TABLE..."`,
So that the overall Desktop and Mobile experience complies with Direction C (`DESIGN.md` / `EXPERIENCE.md`) across 100% of screens, including those previously `PASSED` (`FR-1`, `FR-3`, `FR-28`, `FR-32`, `FR-33`, `UX-DR1`, `UX-DR2`, `UX-DR13`, `UX-DR16`, `NFR-A11Y-1`, `UJ-8`, `UJ-13`, `UJ-14`, `UJ-17`, `UJ-20`).

**Dependencies:** Depends on `Stories 22.1`..`22.5`.
**REM covered:** `REM-17`, `REM-18`, `REM-19`, `REM-20`, `REM-21`.
**Anchored CAPs (`failed_e2e`):** `CAP-068` (+ cross-cutting compliance `CAP-042`, `CAP-060`, `CAP-061`, `CAP-064`, `CAP-065`, `CAP-067`, `CAP-071`, `CAP-074`, `CAP-075`, `CAP-200`, `CAP-203`).
**Impacted files:** `packages/ui/src/primitives/{FourZoneDirectionCShell,FourZoneSidebarRail,FourZoneTopHeaderSection,MobileCompanionView,ProgressiveDay0AccostageBanner,StreamlinedCockpitView,AssistantSpeedSelectorAndStreamView}.tsx`, `packages/ui/src/styles/tokens.css`, `apps/web/src/components/{ShellContextualHelpColumn,_contextualHelpSections,shellPresets,shellScopeOptions}.ts*`, `packages/orcia-core/src/orcia_core/catalog/contextual_help.py`, `docs/help/{fr,en}/*.md`.

**Acceptance Criteria:**

**Given** a Mobile viewport (`390×844`, `< 768px`)
**When** `FourZoneDirectionCShell` renders the shell via `useResponsiveBreakpoint()`
**Then** the left rail sidebar disappears in favor of a fixed `3`-tab bottom bar (`Cockpit`, `My Assistant / Arbitration`, `Decisions`), `TopHeaderBar` fits on `1` line (`min-w-0`), Desktop-only routes (`/settings`, `/organization`, `/processes/studio/*`) display the dedicated banner, no `<select>` or button overflows beyond `390px` (including `/activity` and `/cockpit`), and in `/assistant` the streamed response remains visible above a clean `2`-line composer.

**Given** Desktop navigation in `FourZoneSidebarRail` and `FourZoneTopHeaderSection`
**When** the user navigates through screens (`Cockpit`, `/profile`, `/help`, `/finops`, `/spaces`, `/settings`)
**Then** the sidebar displays strictly the `8` entries from `DESIGN.md` (`Cockpit`, `My Assistant`, `My Processes`, `My Agents`, `My Spaces`, `FinOps`, `Settings`, `Help`), the Stacked Dual Switcher (`Team / BU` + `Space`) appears at the top of the sidebar, the clickable Breadcrumb appears in `TopHeaderBar`, and `Cockpit` is no longer erroneously highlighted on `/profile` or `/help`.

**Given** the right contextual help column (`340px`) and post-admin Cockpit
**When** the user changes route or clicks an `ⓘ` button, or inspects the Cockpit after creating `Alice Admin E2E`
**Then** `contextual_help.py` and `docs/help/{fr,en}/*.md` serve a sheet dedicated to the active route (4-section format, zero `Chef1`/`aqwZSX`, zero lock-in to `@1.1.0`), `ProgressiveDay0AccostageBanner` accurately reflects PG18 (`Step 1` checked/collapsed after admin creation, `Step 2` unchecked if `0` `org_units`, explicit label `Onboarding X/5`, zero `"LOCK TABLE users IN EXCLUSIVE MODE"`), and the Cockpit does not exceed `3` major blocks.

---

### Story 22.7: UX/UI Polish (`0` Counters/Modals, Actionable RFC 9457 Errors, Grids, Studio V2, Assistant/`⌘K`, `€` Currency/FR Dates, `(!)` Contrast) & Complete Purge of Technical Jargon (`REM-22`, `REM-23`, `REM-26`, `REM-27`, `REM-28`, `REM-29`, `REM-30`, `REM-31`, `REM-32`)

As a Business User, Auditor & UX Lead (`Sally`, `Claire`, `Yanis`),
I want to hide `0` counters and convert permanent forms into `+ New...` modals, display actionable RFC 9457 banners on any HTTP error, completely purge technical jargon and raw constants from the UI/SSE, standardize display on `€` and localized FR dates, fix `/finops`/`/profile`/`/ontology`/Studio/`/agents` MCP/`/assistant`/`⌘K` grids, and remove red `(!)` badges from blue primary buttons,
So that every ORCIA screen achieves an impeccable standard of ergonomics, WCAG 2.2 AA contrast, and business language with zero implementation terms (`FR-25`, `FR-26`, `FR-32..FR-36`, `NFR-A11Y-1`, `NFR-OBS-1`, `UX-DR1`, `UX-DR11`, `UX-DR12`, `UJ-1`..`UJ-20`).

**Dependencies:** Depends on `Story 22.6`.
**REM covered:** `REM-22`, `REM-23`, `REM-26`, `REM-27`, `REM-28`, `REM-29`, `REM-30`, `REM-31`, `REM-32`.
**Impacted CAPs (cross-cutting UX):** `CAP-002`, `CAP-003`, `CAP-010`, `CAP-023`, `CAP-030`, `CAP-051`, `CAP-052`, `CAP-054`, `CAP-060`, `CAP-062`, `CAP-065`, `CAP-069`, `CAP-073`, `CAP-075`, `CAP-080`, `CAP-082`, `CAP-083`, `CAP-090`, `CAP-091`, `CAP-100`, `CAP-140`, `CAP-150`, `CAP-160`, `CAP-200`, `CAP-201`.
**Impacted files:** `apps/web/src/i18n/locales/*.ts`, `packs/*/help/**/*.md`, `packages/ui/src/primitives/{AssistantThinkingSubWindow,WorkflowStudioHeaderBar,StudioCopilotSidebar,RemoteServiceTestBenchAndMcpExposureView,FinopsGovernanceDashboardView,UserProfileOverviewPage,CommandPaletteModal,AgentExecutionTrace}.tsx`, `packages/ui/src/components/DisabledButtonAlertIndicator.tsx`, `apps/web/src/features/*`.

**Acceptance Criteria:**

**Given** the `/processes`, `/gates`, `/agents`, `/spaces`, `/profile` views and any failing `@orcia/api-client` mutation (`403`/`404`/`422`)
**When** collections are empty (`total === 0`) or an API request fails
**Then** `0` badges/counters are hidden, creating a process or space goes through an `<OrciaDialog>` modal (`+ New process` / `+ New space`), and any HTTP error triggers `<OrciaAlertBanner>` translated from RFC 9457 into actionable business language (zero silent failures).

**Given** the `i18n` dictionaries, `packs/*/help/**/*.md`, `AssistantThinkingSubWindow`, and `AgentExecutionTrace`
**When** the user navigates through the entire application (including `12-epic16` reflexive traces, `19-orchestration` arbitration, `/settings/packs`, `/finops`, `/ontology`, and `/spaces`)
**Then** no raw constant or internal jargon (`SYNTHESIS_READY`, `OAUTH2_PASSTHROUGH`, `TECH_LEAD`, `IMMUTABLE`, `PAUSE_AND_ESCALATE`, `OPT_A_*`, `OPT_B_*`, `PENDING`, `Speed 2 (450 ms)`, `DeclarativePackLoader`, `orcia-connectors`, `WritePreviewCard`, `packs/<domain>/`, `Cognitive Tier`, `Guardrails`, `Dry-Run`, `AES-256-GCM`, `1024-dim RAG`, `demande_source`, `(published)`/`(draft)`, `[STALE_WARNING]`, raw routes) appears on screen; all amounts use `€` and all dates use `Intl.DateTimeFormat(locale)` (`dd/mm/yyyy`).

**Given** grids, Studio V2, `/agents` MCP, `/assistant`, `⌘K`, and disabled primary buttons
**When** rendered at `1440×900`
**Then** `/finops` (`4` KPIs + 1-line tabs), `/profile` (`2×2` or `4×1`), and `/ontology` (`2×2`) are balanced; Studio V2 removes the duplicate version and `Request` overflow; `/agents` MCP removes the left gap; `+ New conversation` is styled as a secondary button, the center block is offloaded to `ⓘ`, `⌘K` hides empty sections; numbered titles and double `||` are removed; and `DisabledButtonAlertIndicator` removes the red `(!)` badge from blue buttons and the active sidebar tab while avoiding excessive truncation.

---

### Story 22.8: Activation of `5` Anti-Regression CI Guards + `4` Anti-False-Positive Locks, `ORCIA_E2E_SEED_FIXTURES` Purge & Cold PG18 Readback, `100%` SQL Assertion Coverage across `55` `test(...)` Blocks, `ORCIA_E2E_CAMPAIGN_DIR` Parameterization & `< 35s` Budget (`REM-33`, `REM-34`)

As a Tech Lead, Architect & QA Automation (`Amelia`, `Winston`, `Sally`),
I want to activate the `5` automated anti-regression CI guards (UI anti-jargon, `display: none` ban, Tailwind CSS integrity + Direction C tokens / WCAG AA contrast, `[LAYER_5_*]` & `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` ban, Desktop/Mobile Playwright geometry check) **and** the `4` anti-false-positive locks from the Epic 21 RCA (`e2e-testids-sync-audit.test.ts`, OpenAPI-typed Playwright helper `typedApiRequest.ts` + static guard `e2e-openapi-helper-audit.test.ts`, full purge of `ORCIA_E2E_SEED_FIXTURES="1"` replaced by real API creation + cold PostgreSQL 18 readback `reloadColdFromPg()` via `POST /api/v1/_e2e/evict-memory-caches` active only when `ORCIA_ENV == "e2e"`, anti-Goodhart rewrite of `zero-dead-buttons-and-silent-catches-audit.test.tsx` under real `<RouterProvider>` + `[role="alert"]` silent HTTP failure probe), generalize effective PostgreSQL 18 `SELECT` assertions across **100% of the `55` E2E `test(...)` blocks (`110` scenarios)** with `test_e2e_sql_coverage_audit.py`, parameterize `ORCIA_E2E_CAMPAIGN_DIR` (targeting `e2e-campaign-epic-22`) in the harness, and optimize E2E runtimes under `< 35 s`,
So that no Vitest or Playwright test can falsely pass on orphaned `data-testid` attributes, untyped payloads, pre-injected fixtures, or RAM cache, while preparing `Story 22.8a`, then the full campaign `Story 22.9`, and `Story 22.10` (`AD-17`, `NFR-TEST-1`, `NFR-PERF-1`, `NFR-A11Y-1`). *(Note: Fail-Closed hardening of `vitest.setup.ts`, the override-free Composition Root test, and full GitHub Actions CI are carried by `Story 22.8a`, the full E2E campaign + PNG captures + Sally × Winston audit + `capabilities.yaml` by `Story 22.9`, and Tech Lead reports + Epic 23 initialization by `Story 22.10`.)*

**Dependencies:** Depends on `Stories 22.1`..`22.7`. Precedes `Story 22.8a`.
**REM covered:** `REM-33`, `REM-34`.
**CAPs covered:** `CAP-100` (`hygiene` — CI hardening, anti-false-positive locks & `100%` E2E SQL coverage preparing `22.8a` then `22.9`).
**Impacted files:** `apps/web/src/__tests__/anti-jargon-and-secrets-ui-audit.test.ts`, `apps/web/src/__tests__/no-hidden-legacy-panels-audit.test.ts`, `apps/web/src/__tests__/css-class-integrity-audit.test.ts`, `apps/web/src/__tests__/e2e-testids-sync-audit.test.ts`, `apps/web/src/__tests__/e2e-openapi-helper-audit.test.ts`, `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`, `apps/web/e2e/support/{layoutGeometryAssertions,e2eCaptureFixture,typedApiRequest}.ts`, `apps/web/playwright.config.ts`, `apps/api/src/orcia_api/routers/` (`_e2e/evict-memory-caches` when `ORCIA_ENV == "e2e"`), `tests/unit/test_no_raw_enum_codes_in_ui_streams.py`, `tests/unit/test_e2e_sql_coverage_audit.py`, `apps/web/e2e/*.spec.ts` (PG18 assertions on `55/55` `test(...)` blocks and `< 35 s` budget).

**Acceptance Criteria:**

**Given** the initial `5` CI guards + `4` anti-false-positive locks of Story `22.8`
**When** `pnpm turbo run lint typecheck test` and `.venv/bin/pytest` run
**Then** (1) `anti-jargon-and-secrets-ui-audit.test.ts` guarantees `0` banned terms in `i18n`, `_contextualHelpSections.ts`, `packages/ui/src`, and `docs/help/`; (2) `no-hidden-legacy-panels-audit.test.ts` guarantees `0` `display: none` on business panels and `100%` of `role="dialog"` via `Portal`; (3) `css-class-integrity-audit.test.ts` checks CSS compilation, Direction C token consistency, and absence of inline styles violating WCAG AA; (4) `test_no_raw_enum_codes_in_ui_streams.py` guarantees `0` `[LAYER_5_*]` in DTOs/streams and `0` `ORCIA_DISABLE_PG_BOOTSTRAP_SYNC` outside unit tests; (5) `e2e-testids-sync-audit.test.ts` checks that `100%` of `data-testid` targeted in `apps/web/e2e/*.spec.ts` exist in `apps/web/src/` or `packages/ui/src/`; (6) `e2e-openapi-helper-audit.test.ts` bans raw `page.request.post/put/patch` calls in favor of `typedApiRequest.ts` typed against `packages/api-client`; (7) `zero-dead-buttons-and-silent-catches-audit.test.tsx` mounts views under a real `<RouterProvider>` without neutral short-circuits and verifies interactive action buttons; and (8) `layoutGeometryAssertions.ts` checks `rect.right <= window.innerWidth + 1`, `elementFromPoint`, the `[role="alert"]` probe on any HTTP `>= 400` response, and Direction C / WCAG AA compliance.

**Given** the `24` Playwright specs (`55` `test(...)` blocks producing `110` scenarios Desktop `1440×900` + Mobile `390×844`) and the static test `tests/unit/test_e2e_sql_coverage_audit.py`
**When** the E2E SQL coverage audit, `ORCIA_E2E_SEED_FIXTURES` purge, and `14-auth` / `16-ai-models` targeting run
**Then** `ORCIA_E2E_SEED_FIXTURES="1"` is completely removed from `apps/web/playwright.config.ts` and `apps/web/e2e/`, E2E mutations execute `reloadColdFromPg()` (calling `POST /api/v1/_e2e/evict-memory-caches` active only when `ORCIA_ENV == "e2e"` and returning `404` otherwise) followed by a page reload confirming cold PG18 persistence, **100% of the `55` E2E `test(...)` blocks (`55/55`)** run at least one real PostgreSQL 18 `SELECT` assertion (`queryPgCount`/`queryPgRows`) tailored to the tested domain (`test_e2e_sql_coverage_audit.py`), `e2eCaptureFixture.ts` supports `ORCIA_E2E_CAMPAIGN_DIR`, and slow journeys (`14-auth` #2, `16-ai-models` #2) are optimized under `< 35 s` (`REM-33`).

**Given** the Python + TypeScript pyramid validated after these additions
**When** `.venv/bin/pytest`, `pnpm turbo run lint typecheck test`, `lint-imports`, and `lint_spine.py` run
**Then** all unit, static, and architectural checks pass with `>= 90%` unit coverage and `0` anomalies, unblocking `Story 22.8a` and then the campaign in `Story 22.9`.

---

### Story 22.8a: Fail-Closed Hardening of `vitest.setup.ts`, Override-Free Composition Root Test & Full GitHub Actions CI

As a Platform Architect, Tech Lead & DevOps (`Winston`, `Amelia`),
I want to split (`< 350` lines) and convert the `apps/web/src/__tests__/vitest.setup.ts` harness to **Fail-Closed** mode dynamically validated against `packages/api-client/openapi.json` (strict UUIDv7 on `format: "uuid"` rejecting `"ws-1"`, `required` and `additionalProperties: false` validation, removal of catch-all fallback `return jsonResponse({})` in favor of explicit rejection), eliminate any silent RAM memory fallback in `packages/orcia-core` and prove via a new Layer 2 integration test (`tests/integration/test_composition_root_zero_ram_silo_postgres18.py`) that `create_app()` started **with zero `dependency_overrides` and zero manual `app.state.*` injection** persists and reads back data in PostgreSQL 18 (cleaning up `app.state.dbos_uow = uow` in `test_epics_1_7_vertical_sql_wiring_postgres18.py` and locking via AST audits `test_integration_no_manual_app_state_audit.py` and `test_zero_orphan_sql_adapters_audit.py`), and deploy the full GitHub Actions workflows (`.github/workflows/ci.yml` + `.github/workflows/e2e.yml` sharded into `4` `--retries=0` shards, combined coverage `--cov=packages/orcia-core --cov-fail-under=90` and Shift-Left contract),
So that no Frontend/Backend DTO schema drift, no RAM silo hidden behind an `app.state` mock in integration tests, and no regression across ORCIA layers `1..5` can ever pass a PR without a blocking failure (`AD-17`, `AD-19`, `NFR-TEST-1`, `GEMINI.md` §3/§6).

**Dependencies:** Depends on `Story 22.8` (and `Stories 22.1`..`22.7`). Precedes `Story 22.9`.
**CAPs covered:** Cross-cutting CI/Testing hygiene & `AD-17` (`CAP-100` remains `foundation` / `live` / `runtime`).
**Impacted files:** `apps/web/src/__tests__/vitest.setup.ts` (split `< 350` L + modular helpers under `apps/web/src/__tests__/mocks/`), `packages/api-client/openapi.json`, `packages/orcia-core/src/orcia_core/**` (purge residual RAM fallbacks), `tests/integration/test_composition_root_zero_ram_silo_postgres18.py`, `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py`, `tests/unit/test_integration_no_manual_app_state_audit.py`, `tests/unit/test_zero_orphan_sql_adapters_audit.py`, `.github/workflows/ci.yml`, `.github/workflows/e2e.yml`, `docs/testing-strategy.md`.

**Acceptance Criteria:**

**Given** the file `apps/web/src/__tests__/vitest.setup.ts` split into `< 350`-line modules backed by `packages/api-client/openapi.json`
**When** an `@orcia/api-client` call in a Vitest test targets a non-existent route, a missing field (`required`), an unknown field (`additionalProperties: false`), or an invalid ID such as `"ws-1"` on a `format: "uuid"` parameter
**Then** the *Fail-Closed* harness raises an explicit error and immediately fails the test (`0` `return jsonResponse({})` fallback), and `pnpm --filter @orcia/web test` + `typecheck` pass 100% with zero false negatives or `isJsdom` short-circuits.

**Given** the real `create_app()` Composition Root started against `PostgreSQL 18 + Redis 7.4` (`testcontainers`) with zero `app.dependency_overrides` and zero manual `app.state.*` injection
**When** `tests/integration/test_composition_root_zero_ram_silo_postgres18.py`, `test_epics_1_7_vertical_sql_wiring_postgres18.py` (cleaned of `app.state.dbos_uow = uow`), and static audits `test_integration_no_manual_app_state_audit.py` + `test_zero_orphan_sql_adapters_audit.py` execute
**Then** all critical endpoints persist and read cold from PostgreSQL 18 without any RAM silo, `0` files in `tests/integration/` manually inject `app.state.*`, and `100%` of SQL adapters in `_internal/sql_*.py` have at least one active caller outside `tests/`.

**Given** the GitHub Actions workflows `.github/workflows/ci.yml` and `.github/workflows/e2e.yml` (`4` Playwright `--retries=0` shards)
**When** full workflow validation and the local pyramid (`pytest` combined coverage `--cov=packages/orcia-core --cov-fail-under=90`, `ruff`, `mypy --strict`, `lint-imports`, `pnpm turbo run lint typecheck test`, `lint_spine.py`, `pnpm site:check`) execute
**Then** all `5` `AD-17` layers and combined coverage `>= 90%` pass, and blocking CI is operational prior to launching the full E2E campaign in `Story 22.9`.

---

### Story 22.9: Full PostgreSQL 18 Truth E2E Campaign, Final PNG Captures (Passes & Failures), Summary & Sally × Winston Cross-Audit

As a UX Designer (`Sally`), Architect (`Winston`) & Tech Lead (`Amelia`),
I want to run the entire Playwright E2E campaign (`00..21` + `shell.spec.ts`, `110` Desktop `1440×900` and Mobile `390×844` scenarios) with zero retries and no early stopping (`--retries=0 --max-failures=0 --timeout=35000`) with `ORCIA_E2E_CAMPAIGN_DIR=docs/implementation-artifacts/e2e-campaign-epic-22`, archive all final-state PNG screenshots (passes and failures), write the factual execution summary, conduct the **Sally (UX) × Winston (Architecture)** cross-audit on all results and captures, and honestly update `docs/product/capabilities.yaml`,
So that ORCIA has exhaustive, verifiable post-Epic 22 remediation runtime evidence on PostgreSQL 18 and uncompromisingly identifies any residual failure or UX/Architecture improvement axis (`AD-17`, `NFR-TEST-1`, `GEMINI.md` §5).

**Dependencies:** Depends on `Story 22.8` and `Story 22.8a`. Precedes `Story 22.10`.
**CAPs covered:** Real runtime verification of `100%` of the `65` capabilities (`62` `feature` + `3` `foundation`, `CAP-001`..`CAP-203`) in `docs/product/capabilities.yaml`.
**Impacted files:** `docs/implementation-artifacts/e2e-campaign-epic-22/playwright-results.json`, `docs/implementation-artifacts/e2e-campaign-epic-22/manifest.jsonl`, `docs/implementation-artifacts/e2e-campaign-epic-22/screenshots/**/*.png`, `docs/implementation-artifacts/e2e-campaign-epic-22/bilan-execution-tests-e2e-epic-22.md`, `docs/implementation-artifacts/e2e-campaign-epic-22/notes-audit-sally-ux.md`, `docs/implementation-artifacts/e2e-campaign-epic-22/notes-audit-winston-architecture.md`, `docs/implementation-artifacts/e2e-campaign-epic-22/synthese-remediation-sally-winston-epic-22.md`, `docs/product/capabilities.yaml`, `infra/scripts/uj_e2e_coverage.py` (active campaign results reference).

**Acceptance Criteria:**

**Given** all `24` Playwright specs (`110` Desktop `1440×900` + Mobile `390×844` scenarios) configured with `ORCIA_E2E_CAMPAIGN_DIR=docs/implementation-artifacts/e2e-campaign-epic-22`
**When** the full E2E campaign runs against PostgreSQL 18 + `pgvector` + Redis 7.4 with `--retries=0 --max-failures=0 --timeout=35000`
**Then** all `24` specs execute to completion without any `test.skip`/`test.fixme` hiding a failure, and all raw artifacts are archived in `docs/implementation-artifacts/e2e-campaign-epic-22/`: `playwright-results.json`, `manifest.jsonl` (`110` entries), and `100%` of final-state PNG captures (passes and failures alike) under `screenshots/`.

**Given** the raw artifacts (`playwright-results.json`, `manifest.jsonl`, `screenshots/**/*.png`)
**When** the summary and **Sally × Winston** cross-audit are conducted
**Then** `bilan-execution-tests-e2e-epic-22.md` inventories exact results (`passed`, `failed`, `timedOut`, `skipped`, `F5` and PG18 `SELECT` assertions), `notes-audit-sally-ux.md` analyzes Desktop/Mobile PNG captures (ergonomics, clutter, jargon, accessibility), `notes-audit-winston-architecture.md` evaluates `AD-1`..`AD-24` compliance, and `synthese-remediation-sally-winston-epic-22.md` consolidates each residual failure and prioritized improvement item (`P0`..`P3`) into structured workstreams.

**Given** the real state observed in `docs/implementation-artifacts/e2e-campaign-epic-22/playwright-results.json`
**When** `docs/product/capabilities.yaml` is updated and validated by `pnpm site:sync && pnpm site:check`
**Then** every capability whose associated E2E specs are `100%` green transitions to `verification: runtime` (updated `verified_at`, `e2e_remediation_ref` removed), whereas any capability touched by at least one residual failure is honestly kept/marked as `verification: failed_e2e` for treatment in `Story 22.10` / `Epic 23`.

---

### Story 22.10: Individual Tech Lead Reports for Failing Tests & Sally × Winston Plan, Global Remediation Plan & Epic 23 Initialization

As a Tech Lead (`Amelia`) & Architect (`Winston`),
I want to conduct GitNexus impact analysis (`repo: "ORCIA"`) on findings from the Epic 22 campaign, write individual Tech Lead Reports (`23-1-...` to `23-N-...`) for each coherent batch covering failing E2E tests and improvement points from the Sally × Winston plan (`synthese-remediation-sally-winston-epic-22.md`), produce the global remediation plan `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md`, and completely initialize **Epic 23** in `epics.md`, `sprint-status.yaml`, and `capabilities.yaml` with an automated test `tests/unit/test_epic22_to_epic23_traceability.py`,
So that every residual failure or improvement identified at the end of Epic 22 starts in Epic 23 with total traceability and zero blind spots (`GEMINI.md` § Policy, `AD-17`).

**Dependencies:** Depends on `Story 22.9`. Closes Epic 22.
**CAPs covered:** `none (documentation governance & Epic 23 planning — links every residual failed_e2e capability and every Sally × Winston Epic 22 workstream)` — classification: `doc`.
**Impacted files:** `docs/implementation-artifacts/tech-lead-reports/23-1-*.md` .. `23-N-*.md`, `docs/implementation-artifacts/tech-lead-reports/README.md`, `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md`, `docs/planning-artifacts/epics.md` (`Epic 23` addition), `docs/implementation-artifacts/sprint-status.yaml` (`epic-23` + `23-1..23-N` addition, closing `epic-22: done`), `docs/product/capabilities.yaml` (`e2e_remediation_ref` references), `tests/unit/test_epic22_to_epic23_traceability.py`.

**Acceptance Criteria:**

**Given** all failing E2E tests in `bilan-execution-tests-e2e-epic-22.md` and improvement points in the Sally × Winston plan (`synthese-remediation-sally-winston-epic-22.md`)
**When** the Tech Lead runs GitNexus impact analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` with `repo: "ORCIA"`) on the affected symbols and modules
**Then** all residual E2E failures and Sally × Winston improvement points are grouped into `N` coherent batches (`Story 23.1` to `Story 23.N`), each equipped with an individual pre-implementation Tech Lead Report (`docs/implementation-artifacts/tech-lead-reports/23-1-...-tech-lead-report.md` .. `23-N-...`) compliant with `TECH-LEAD-REPORT-TEMPLATE.md` and registered in `docs/implementation-artifacts/tech-lead-reports/README.md`.

**Given** the global remediation plan `docs/planning-artifacts/sprint-change-proposal-2026-11-18-epic-23-remediation-plan.md`
**When** it consolidates the Epic 23 roadmap
**Then** it contains wave-based scheduling and complete matrices linking each residual E2E failure, each Sally × Winston improvement item, and any `CAP-*` in `failed_e2e` to a Story `23.k` and its Tech Lead report `23-k-*`.

**Given** the complete initialization of **Epic 23** in `epics.md`, `sprint-status.yaml`, and `capabilities.yaml`, as well as `tests/unit/test_epic22_to_epic23_traceability.py`
**When** `.venv/bin/pytest tests/unit/test_epic22_to_epic23_traceability.py`, `.venv/bin/python scripts/check_implementation_docs.py`, and `pnpm site:sync && pnpm site:check` run
**Then** `100%` bidirectional traceability is proven (zero orphan E2E failures or Sally × Winston points), `epic-22` transitions to `done`, and `Epic 23` is ready for immediate execution.

---
