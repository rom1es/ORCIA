## Epic 24: Post-`23.7` `Case B` Final Remediation — PG18 Persistence (Jira Staged, MCP, VSM v2), UUIDv7 Triggers, Tailwind v4 CSS Redesign, Zone 4 Navigation, Zero Jargon, User Fixes (`USER24-BUG-1..6`) & `52/52` Desktop Proof

Resolve all remnants identified when **`Case B`** of `Story 23.7` was triggered (`e2e-campaign-epic-23/`, commit `dd2d382`: `8` Desktop failures/timeouts `#15`, `#16`, `#40`, `#41`, `#45`, `#47`, `#48`, `#49`, `17` findings `UX23-01`..`UX23-17` = `1 P0` + `9 P1` + `5 P2` + `2 P3`, `12` diagnostics `ARCH24-01`..`ARCH24-12`, `12` remediations `REM24-01`..`REM24-12`, and the `6` user reports `USER24-BUG-1..6`) in accordance with the master plan [`docs/planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](./sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md), in **3 waves** (`Stories 24.1`..`24.7`), with strict guarantee of PostgreSQL 18 persistence without phantom RAM state or Day 0 regression (`CAP-042` remaining explicitly linked to `ACTION_ITEM-23.6`) and conditional exit without an infinite loop into an Epic 25.

---

### Story 24.1: PostgreSQL 18 Persistence of Jira Staged Actions, MCP Proposals & VSM v2 Workflow

As an Architect (`Winston`) & Tech Lead (`Amelia`),
I want to eliminate RAM storage in `MultiProjectJiraStagedActionService` (`459` L $\rightarrow$ `< 300` L), `GovernedMcpServerService`, and `SqlWorkflowDefinitionsV2Store` by wiring strict PostgreSQL 18 adapters via `apps/api/src/orcia_api/dependencies/` and removing the lazy helpers `_get_jira_service`/`_get_mcp_service` as well as `get_vsm_store()`/`get_runs_store()` in `_workflows_helpers.py`,
So that Jira staged actions (`06 #15`), MCP proposals (`19#2 #47`), and the `11`-step VSM workflow (`20#1 #48`, `UX23-01` `P0`) durably survive cold PG18 reloads and multi-worker restarts (`REM24-01`, `REM24-02`, `ARCH24-01`, `ARCH24-02`, `ARCH24-12`).

**Dependencies:** Wave 0 (prerequisite for `24.4`, `24.6`, `24.7`).
**CAPs covered:** `CAP-020`, `CAP-021`, `CAP-024`, `CAP-030`, `CAP-031`, `CAP-032`, `CAP-033`, `CAP-140` (`8` Desktop `failed_e2e` capabilities).
**Impacted files:** `infra/migrations/versions/*`, `infra/scripts/maintenance/_first_boot_reset_guards.py`, `packages/orcia-connectors/src/orcia_connectors/jira_actions.py`, `packages/orcia-core/src/orcia_core/orchestration/mcp_server.py`, `packages/orcia-core/src/orcia_core/workflows/_internal/sql_workflows_v2.py`, `apps/api/src/orcia_api/routers/jira_and_mcp.py`, `apps/api/src/orcia_api/routers/_workflows_helpers.py`, `apps/api/src/orcia_api/dependencies/reflexive_execution.py`, `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** a Jira staged action (`06 #15`) or an MCP governance proposal (`19#2 #47`) submitted via FastAPI on the real `create_app()` Composition Root
**When** the service persists the mutation into the PG18 `jira_staged_actions` / governed MCP table and publishes the event to `domain_events_outbox`
**Then** a direct `SELECT` query on PostgreSQL 18 confirms the record (`UUIDv7`), state remains unchanged after cache eviction / backend restart / `F5` reload, zero lazy helpers `_get_jira_service`/`_get_mcp_service` remain in `jira_and_mcp.py`, and `jira_actions.py` (`459` L) as well as `GatesAdaptiveHumanReviewSection.tsx` (`378` L) are split under `< 300` L.

**Given** the `VSM v2` process studio (`20#1 #48`) and the PG18 `vsm_definitions_v2` table
**When** the backend starts in application mode with `strict_sql=True` and the idempotent VSM/packs seeder executed
**Then** `SqlWorkflowDefinitionsV2Store` is injected solely from `dependencies/` (removal of `get_vsm_store()`/`get_runs_store()` in `_workflows_helpers.py`), the canonical `11`-step workflow loads and survives `F5` (`0` phantom state `UX23-01`), and every new mutable table is registered in `_first_boot_reset_guards.py`.

---

### Story 24.2: Collision-Free UUIDv7 Triggers, `await` Waivers, PG18 Starlark DNA & `default-ws` Purge (`USER24-BUG-6`)

As a Tech Lead (`Amelia`) & Architect (`Winston`),
I want to fix the temporal collision `f"trg-{tid[:8]}"` in `_triggers_lifecycle_ops.py:46-47` (optional exposed `trigger_key`), enforce `await` + `submitting` state + PG18 persistence for waivers and Starlark DNA mechanisms (`dna_starlark_and_glossary_lifecycle.py` `447` L $\rightarrow$ `< 350` L), purge every `"default-ws"`/`"ws-claims-alpha"`/`"ws-[m]on-compte"` fallback (stopping mounting `/spaces` detail/DNA at `0` spaces), and wire rendering of the 5 tabs in `WorkspaceFiveTabsAndExternalRebaseView.tsx` to `activeTab`,
So that two sequential trigger creations (`20#2 #49`) never collide on the `UUIDv7` key again and space governance (`17#3 #40`, `UX23-06`, `USER24-BUG-6`) relies exclusively on real spaces persisted in PostgreSQL 18 (`REM24-03`, `REM24-04`, `ARCH24-03`, `ARCH24-04`).

**Dependencies:** Wave 0 (parallelizable with `24.1` and `24.3`).
**CAPs covered:** `CAP-010`, `CAP-011`, `CAP-081`, `CAP-084`, `CAP-180`, `CAP-201` (`6` Desktop `failed_e2e` capabilities).
**Impacted files:** `packages/orcia-core/src/orcia_core/orchestration/_triggers_lifecycle_ops.py`, `packages/orcia-core/src/orcia_core/orchestration/dna_starlark_and_glossary_lifecycle.py`, `apps/api/src/orcia_api/dependencies/workspace_and_packs.py`, `apps/api/src/orcia_api/routers/workflow_triggers.py`, `apps/api/src/orcia_api/routers/workspace_governance.py`, `apps/web/src/features/workspaces/WorkspaceDnaAndWaiversSection.tsx`, `apps/web/src/features/workspaces/index.tsx`, `packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx`, `WorkflowTriggersModal`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** two or more triggers created sequentially within the same second via `WorkflowTriggersModal` or `POST /api/v1/workflows/.../triggers` (`20#2 #49`)
**When** `execute_create_trigger` generates a key (via full/`[-12:]` entropy suffix of `tid`, never `tid[:8]`) or uses the optional `trigger_key` field
**Then** `100%` of created triggers are distinctly persisted in `workflow_triggers` with zero `409`/collision errors (except explicit user duplicates returned as readable RFC 9457 `409`).

**Given** the `/spaces` page with `0` spaces and then with a real space (zero `"default-ws"`, `"ws-claims-alpha"`, or `"ws-[m]on-compte"` fallback, `17#3 #40`, `USER24-BUG-6`)
**When** the user visits `/spaces` with no spaces, then creates a space, switches tabs in `WorkspaceFiveTabsAndExternalRebaseView`, and saves a waiver or compiles a Starlark DNA rule
**Then** at `0` spaces neither `WorkspaceDnaAndWaiversSection` nor `default-ws` is mounted, the 5-tab panel switches faithfully according to `activeTab` (Tab 5 `Members & Team` no longer displays `2. DOCUMENTS & SOURCES`), the waiver/DNA HTTP request is awaited via `await` with a `submitting` indicator, the signed Starlark mechanism is read back cold from PostgreSQL 18 via `dependencies/workspace_and_packs.py`, and `dna_starlark_and_glossary_lifecycle.py` (`447` L) is split under `< 350` L.

---

### Story 24.3: MCP Test Bench, `audit_ledger`, End of Optimistic `PASS` & Composition Root Cleanup

As an Architect (`Winston`) & Tech Lead (`Amelia`),
I want to remove the synchronous optimistic `PASS` from `useCatalogRemoteTestBench.ts`, wire `handleToggleMcp`/`handleActivateRemoteService` to `PUT /api/v1/mcp/exposure` and PG18, align `ADMIN_CONNECTION_TEST` writing into `audit_ledger`, migrate `_speed2_cache` to Redis `300s`, and connect the real healthchecks of `PacksRegistryPage` as well as the real `wfKey` in `cockpit/index.tsx:113`,
So that remote test bench results (`18#5 #45`) reflect the real HTTP response and append-only `audit_ledger` traceability with zero RAM business caches (`REM24-05`, `REM24-06`, `ARCH24-05`, `ARCH24-07`, `ARCH24-12`).

**Dependencies:** Wave 0 (parallelizable with `24.1` and `24.2`).
**CAPs covered:** `CAP-055`, `CAP-082`, `CAP-092`, `CAP-150`, `CAP-200` (`5` Desktop `failed_e2e` capabilities).
**Impacted files:** `packages/orcia-core/src/orcia_core/orchestration/remote_test_bench_and_mcp_exposure.py`, `packages/orcia-core/src/orcia_core/audit_finops/outbox_subscriber.py`, `packages/orcia-core/src/orcia_core/rag/two_speed_search.py`, `apps/api/src/orcia_api/routers/mcp_and_test_bench.py`, `apps/api/src/orcia_api/dependencies/`, `apps/web/src/features/catalog/useCatalogRemoteTestBench.ts`, `packages/ui/src/primitives/RemoteServiceTestBenchAndMcpExposureView.tsx`, `apps/web/src/features/settings/packs/PacksRegistryPage.tsx`, `apps/web/src/features/cockpit/index.tsx`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/24-3-banc-mcp-audit-ledger-fin-pass-optimiste-et-assainissement-composition-root-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** a remote test bench run and MCP activation from `/catalog` (`18#5 #45`)
**When** the user triggers the test and then toggles MCP exposure (`PUT /api/v1/mcp/exposure`)
**Then** no synchronous optimistic `PASS` status appears before receiving `HTTP 200` (HTTP error $\ge 400$ displayed in `[role="alert"]`), an immutable `event_type = 'ADMIN_CONNECTION_TEST'` row is inserted into PG18 `audit_ledger`, MCP exposures and PAT tokens survive `F5` in PG18 (`remote_test_bench_and_mcp_exposure.py` `440` L split `< 350` L), `_speed2_cache` uses Redis `7.4` (`TTL 300s` isolated by context), `PacksRegistryPage` reads real API health, and `cockpit/index.tsx:113` passes the real `wfKey`.

---

### Story 24.4: Tailwind v4 CSS Layering Redesign, Shell Scroll Lock (`USER24-BUG-1`), Tabbed Modals & MCP Keys (`USER24-BUG-4A/4B/5`), `AgentDetail` & WCAG/RGAA Contrast

As a UX Designer (`Sally`) & Tech Lead (`Amelia`),
I want to restore importing `tokens.css` before `virtual:orcia-tailwind.css` in `apps/web/src/main.tsx:1-2` by splitting/wrapping `tokens.css` (`1,266` L) inside `@layer utilities`, lock Desktop vertical scroll (`100dvh`/`overflow: hidden`) on `FourZoneDirectionCShell` (`348` L) with a systematic anti-overflow test (`USER24-BUG-1`), switch `UserSettingsModalDialog` to horizontal `.orcia-ds-tabs` like in "My Spaces" (`USER24-BUG-4A` resolving `UX23-02`), remove the redundant `Settings` entry from `SidebarAccountPopover` keeping only `Personalization` (`USER24-BUG-4B`), reset one-time display of MCP PAT keys upon modal close with readable French labels (`USER24-BUG-5`), port `AgentDetailAndSandboxModal` (`318` L) onto `OrciaDialog`, remove the `150ms` tab transition + unify `[aria-selected="true"]` on `FinopsScopePills`, fix dark contrast `--color-sidebar-active-fg >= 4.5:1`, and eliminate the `#EAF2FB` strip,
So that all screens comply with Direction C with zero responsive regressions (`md:flex-row`, `sm:grid-cols-2 xl:grid-cols-4`), zero vertical overflow outside the workspace viewport, and zero WCAG/RGAA defects (`REM24-07`, `UX23-02..04`, `UX23-13`, `UX23-14`, `UX23-16`, `ARCH24-08`, `ARCH24-11`, `USER24-BUG-1`, `USER24-BUG-4A`, `USER24-BUG-4B`, `USER24-BUG-5`).

**Dependencies:** Wave 1 (after `24.1`).
**CAPs covered:** `none (Direction C cross-cutting hygiene/UX — secures CAP-060, CAP-063, CAP-090, CAP-200 ahead of final campaign 24.7)` — classification: `ux`.
**Impacted files:** `apps/web/src/main.tsx`, `packages/ui/src/styles/tokens*.css`, `packages/ui/src/components/AgentDetailAndSandboxModal.tsx`, `packages/ui/src/primitives/FourZoneDirectionCShell.tsx`, `packages/ui/src/primitives/FourZoneSidebarRail.tsx`, `packages/ui/src/primitives/FourZoneHelpAsideColumn.tsx`, `packages/ui/src/primitives/UserSettingsModalDialog.tsx`, `packages/ui/src/primitives/SidebarAccountPopover.tsx`, `packages/ui/src/primitives/UserSettingsMcpTokensTab.tsx`, `apps/web/src/components/useSidebarAccountSettings.ts`, `packages/ui/src/primitives/finops/*`, `apps/web/src/features/finops/index.tsx`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/24-4-refonte-css-tailwind-tokens-modales-rgaa-contraste-onglets-et-shell-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** the CSS bundle produced by Vite + Tailwind v4 and displayed at `1440×900` in light and dark themes
**When** the user opens `/cockpit`, `/finops`, `/agents`, authentication forms, and the Agent modal (`AgentDetailAndSandboxModal`)
**Then** responsive grids (`sm:grid-cols-2 xl:grid-cols-4`, `md:flex-row`) are no longer overridden by unlayered utilities (`tokens.css` split into `< 350` L partials), `AgentDetailAndSandboxModal` inherits from `OrciaDialog` (`max-h-[82vh]`, sticky footer, full `@slug`), the `150ms` tab fade is removed with uniform `[aria-selected="true"]` on `FinopsScopePills`, `--color-sidebar-active-fg` reaches `>= 4.5:1` in dark mode, the Desktop viewport strictly locks `document.documentElement.scrollHeight <= window.innerHeight + 1` (only internal columns scroll, `0` `#EAF2FB` strip, `0` scroll below the shell, systematically verified in Vitest and Playwright `USER24-BUG-1`), `Onboarding` compacts when runs exist, and `Activity Log →` is aligned in `/finops`.

**Given** the bottom-left Account menu (`SidebarAccountPopover`) and the `Personalization` modal (`UserSettingsModalDialog`)
**When** the user opens the Account menu, switches across the 5 tabs, generates an MCP editor key, then closes and reopens the modal
**Then** the Account menu no longer shows the duplicate `Settings` entry (only `Personalization` remains `USER24-BUG-4B`), the modal uses horizontal `.orcia-ds-tabs` above content (`aria-orientation="horizontal"`, `USER24-BUG-4A`), existing keys display in readable French without `IDE MCP (SPACE · default)` or `60 RPM`, and the banner containing the plaintext secret never reappears after closing and reopening the modal (`USER24-BUG-5`).

---

### Story 24.5: Cockpit Onboarding Identity, "1. Admin Account" Route (`USER24-BUG-2`), Zone 4 Navigation Sync & Day 0 Consistency

As a UX Designer (`Sally`) & Architect (`Winston`),
I want to pass the real `platformAdmin` in `apps/web/src/features/cockpit/index.tsx:207-209` (never `authDisplayName`) and filter Onboarding milestones according to user permissions, fix the non-existent `/welcome-setup` route of milestone `1. Admin Account` to post-admin `/profile` (Day 0 `/cockpit`) and audit all 6 milestones against `router.tsx` (`USER24-BUG-2`), create the dedicated Zone 4 entry `/inbox` (`_contextualHelpSections.ts:242` + `docs/help/{fr,en}/inbox.md`), highlight `help` in the Sidebar on `/showcase`, fix the `/organization`, `/spaces`, and `[Space]` breadcrumbs, display the `6` `/settings` tabs on `1` line, and uniformly lock `My Spaces` before Day 0 admin creation,
So that navigation and progressive onboarding faithfully reflect real rights and the active route from Day 0 with zero `Not Found` (`REM24-08`, `UX23-07`, `UX23-09`, `UX23-15`, `ARCH24-09`, `USER24-BUG-2`).

**Dependencies:** Wave 1 (after `24.2`).
**CAPs covered:** `CAP-050`, `CAP-067` (`2` Desktop `failed_e2e` capabilities, plus non-regression protection for `CAP-005`, `CAP-060`, `CAP-061`, `CAP-064`, `CAP-068`).
**Impacted files:** `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py`, `packages/orcia-core/src/orcia_core/catalog/contextual_help.py`, `docs/help/{fr,en}/inbox.md`, `apps/web/src/components/platformSetupAccostage.ts`, `apps/web/src/features/cockpit/index.tsx`, `apps/web/src/components/{shellPresets.ts,_contextualHelpSections.ts,ShellContainer.tsx}`, `FirstBootAdminSetupModal.tsx`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/24-5-identite-accostage-cockpit-sync-navigation-zone4-et-coherence-jour0-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** an authenticated user (standard or platform administrator) and a stack reset to Day 0 (`pnpm db:reset`)
**When** they visit `/cockpit` (and click "1. Admin Account" or any other milestone in "Step 3: 6-Milestone Journey"), `/inbox`, `/showcase`, `/organization`, `/spaces`, and `/settings`
**Then** clicking `1. Admin Account` (and each of the 6 milestones) lands on a valid route declared in `router.tsx` without ever showing `Not Found` (`USER24-BUG-2`), `Onboarding` shows the true `platformAdmin` (never a non-admin's `authDisplayName`) and only milestones authorized by their permissions, `/inbox` loads its own Zone 4 help (`docs/help/{fr,en}/inbox.md`), `/showcase` highlights `help` in the sidebar, `/organization` no longer depends on the hidden `Settings` parent, `[Space]` appears dynamically in the breadcrumb, `/spaces` no longer duplicates its breadcrumb or active pack footer, `/settings` fits its `6` tabs on `1` line, `My Spaces` is uniformly locked pre-admin with explicitly non-dismissible `FirstBootAdminSetupModal`, and `ShellContainer.tsx` (`378` L) is split under `< 280` L.

---

### Story 24.6: Language-Filtered `Cmd+K` Search, Help Markdown Rendering (`USER24-BUG-3`), Jargon Purge, Pack Counters & Microcopy

As a UX Designer (`Sally`) & Tech Lead (`Amelia`),
I want to filter `HELP_ARTICLE` on `ci.lang = locale` in `sql_federated_search.py` (`portal_and_help.py:106`), replace the red `❓` emoji in `TopHeaderSearchCommand` with `OrciaIcon`, apply Markdown rendering (`renderInlineMarkdownNodes` / `FormattedMarkdownContent`) to all blocks of `ContextualHelpSharedBlocks.tsx` and `ContextualHelpSectionsAndFooter.tsx` ("What often goes wrong", "Frequently asked questions", "A real example", "How to proceed step by step", "Useful landmarks") on `/help` and Zone 4 (`USER24-BUG-3`), translate `100%` of raw enums and values (`PENDING`, `RUNNING`, `PAUSE_AND_ESCALATE`, `OPT_A_*`, `1_NETWORK_TLS_ANTI_SSRF..4_HOT_DRY_RUN`, `COMPLETED`, `PASS`, `HTTP 403`, `(AD-24.7)`, `PostgreSQL 18`, `< 15 s`, `0.5 ms`, `depth=0/1`, bare `0` `CatalogExplorerPanel.tsx:149`), render `PermissionBrokerCard` tips via `FormattedMarkdownContent` + decoded URI, fix the `5`-counter grid of `/settings/packs`, and eliminate all `1440×900` truncations and microcopy defects (`UX23-16`),
So that the French and English interfaces are free of technical jargon, unrendered raw Markdown syntax, multilingual leaks, and typographic flaws (`REM24-09`, `REM24-10`, `UX23-05`, `UX23-08`, `UX23-10..12`, `UX23-16`, `ARCH24-10`, `ARCH24-11`, `USER24-BUG-3`).

**Dependencies:** Wave 1 (after `24.1` and `24.3`).
**CAPs covered:** `CAP-056`, `CAP-057` (`2` Desktop `failed_e2e` capabilities).
**Impacted files:** `packages/orcia-core/src/orcia_core/rag/_internal/sql_federated_search.py`, `apps/api/src/orcia_api/routers/portal_and_help.py`, `packages/ui/src/primitives/TopHeaderSearchCommand.tsx`, `packages/ui/src/primitives/ContextualHelpSharedBlocks.tsx`, `packages/ui/src/primitives/ContextualHelpSectionsAndFooter.tsx`, `packages/ui/src/shell/CatalogExplorerPanel.tsx`, `apps/web/src/i18n/locales/{fr,en}.ts`, `docs/help/fr/*.md`, `apps/web/src/features/settings/packs/PacksRegistryPage.tsx`, `apps/web/src/features/admin/iam/IamSecopsExceptionForm.tsx`, `apps/web/src/features/processes/studio/StudioCopilotSidebar.tsx`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/24-6-recherche-cmdk-filtre-langue-purge-jargon-packs-et-microcopy-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** a session configured in `fr` (or `en`) using `Cmd+K`, `/help`, Zone 4, `/catalog`, `/settings/packs`, `/wizards`, `/ontology`, `/showcase`, `/spaces`, `/finops`, and execution/permission screens
**When** the user runs a search, expands "What often goes wrong" or "Frequently asked questions" in `/help` / Zone 4, views a pack, opens a permission request, or inspects steps at `1440×900`
**Then** `/help` and Zone 4 output formatted HTML (`<strong>`, `<code>`) without any raw `**` asterisks or backticks (`USER24-BUG-3`), `load_federated_search_candidates_pg18` includes no `HELP_ARTICLE` from another language, `TopHeaderSearchCommand` displays a white `OrciaIcon` with no `❓` emoji, no raw technical enum or bare `0` (`CatalogExplorerPanel.tsx:149`) is visible, `PermissionBrokerCard` renders Markdown via `FormattedMarkdownContent` and decodes URIs, `/settings/packs` displays exactly its `5` counters (`4 Skills`) with singular for `n <= 1`, `docs/help/fr/` is purged of `` `@` `` and `L4 → L1`, `1440×900` truncations disappear (`PacksRegistryPage.tsx` `381` L and `IamSecopsExceptionForm.tsx` `403` L split `< 300` L), and `UX23-16` polishes (`/ontology`, `/showcase` `4` tabs, `/wizards`, `My Spaces`, `tiers`, `Cassette`, `0.002 €`) are applied.

---

### Story 24.7: E2E Selector Reconciliation, Milestone Captures, Frozen `52/52` Campaign & Epic 24 Closure

As a QA / Tech Lead (`Amelia`), UX Designer (`Sally`) & Architect (`Winston`),
I want to fix `openCatalogOrAgentsPage` (`apps/web/e2e/support/workspaceAndCatalogHelpers.ts:126-130`) to distinguish `/catalog` (`catalog-explorer-panel`) from `/agents` (`agents-and-skills-manager-view`) and scope `07-spaces-org-and-workspace-persistence.spec.ts:42` to `page.getByRole("main")`, add `< 450 KB` milestone captures (`milestone-*.png`) for `11`-step VSM, HITL drawer, and tripartite/waivers (stabilizing `00 #3/#4` and `04 #12`), then run the frozen Desktop campaign `--project=desktop-cockpit --retries=0 --max-failures=0` into `e2e-campaign-epic-24/`,
So that **`52/52` Desktop scenarios PASS (`0` failed, `0` timedOut, `3` `mobile-only` skipped, `0` flaky)** and the Sally × Winston cross-audit (`0 P0 / 0 P1`) prove runtime completeness to promote the `25` capabilities to `runtime` (`64/65` with `CAP-042` kept on `ACTION_ITEM-23.6`) and close Epic 24 without an infinite loop (`REM24-11`, `REM24-12`, `ARCH24-06`, `UX23-17`).

**Dependencies:** Wave 2 — requires `100%` green closure of `Stories 24.1`..`24.6`.
**CAPs covered:** `CAP-002`, `CAP-080` (`2` directly assigned capabilities + final promotion of the `25` Desktop capabilities to `runtime`; `CAP-042` retained on `ACTION_ITEM-23.6`).
**Impacted files:** `apps/web/e2e/support/workspaceAndCatalogHelpers.ts`, `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts`, specs `00`, `04`, `06`, `17`, `20`, `docs/implementation-artifacts/e2e-campaign-epic-24/**`, `infra/scripts/uj_e2e_coverage.py`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/sprint-status.yaml`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** `Stories 24.1`..`24.6` validated across all 5 `AD-17` layers and the database cleanly reset to Day 0 via `pnpm db:reset` (without `ORCIA_E2E_SEED_FIXTURES`)
**When** `/catalog` (`workspaceAndCatalogHelpers.ts:126-130`) and `07-spaces` (`L42`) selectors are fixed, `milestone-*.png` (`< 450 KB`) milestone captures are added, non-regression of the `6` user fixes (`USER24-BUG-1..6`) is verified in E2E, and the frozen campaign `--project=desktop-cockpit --retries=0 --max-failures=0` is archived in `docs/implementation-artifacts/e2e-campaign-epic-24/`
**Then** the campaign proves **`52/52` Desktop PASS (`0` failed, `0` timedOut, `3` `mobile-only` skipped, `0` flaky)**, `100%` of PNG captures are `< 450 KB`, the Sally × Winston visual and architectural cross-audit attests **`0 P0 / 0 P1`** and visual resolution of `USER24-BUG-1..6`, `PLAYWRIGHT_RESULTS_PATH` switches to `e2e-campaign-epic-24/playwright-results.json`, the `25` Desktop capabilities transition to `verification: runtime` (`64/65`, `CAP-042` unchanged under `ACTION_ITEM-23.6`), `pnpm site:sync && pnpm site:check` passes with `0` errors, and `epic-24` closes as `done` without creating an automatic Epic 25.

---
