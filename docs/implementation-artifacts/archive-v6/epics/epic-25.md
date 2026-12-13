## Epic 25: Day 0 Cockpit Restraint, 9-Entry Shell (My Organization & Administration), Automatic PG18 Personal Space, Reliable AI Models Hub & My Assistant / RAG Decoupling (AD-24)

Fix the UX and architectural frictions observed post-Epic 24 during real Day 0 usage: automatically provision a private Personal Space (`PRIVATE_USER` PG18) for every user without breaking the `0` user / `0` workspace ground truth after `pnpm db:reset`, unify the Onboarding Guide (`6` milestones including `4. First Team Space`, non-collapsible while `< 6/6`), enable `My Processes` as soon as `1` active AI model exists, align the shell to **9 fixed entries** (`My Organization` open to everyone under `My Spaces`, `Administration` strictly `5` tabs reserved for `PLATFORM_ADMIN` / `SECOPS`, single clickable `[O] ORCIA › <Screen>` logo in `TopHeaderBar`, single `Active Space` switcher grouped by `Personal` + `Team / BU`, removal of `ⓘ` and `Active context`), purge RAM demo residues (`marc.lead@orcia.io`, `DEFAULT_ARBITRATION_OPTIONS`) and empty waiting blocks from the `Cockpit`, make PG18 deletion and localized error feedback reliable in the AI Models Hub (`<OrciaSpinner />`, hiding reindexing when `0` documents are indexed), and decouple `My Assistant` (active as soon as `1` `chat` model exists without an `embedding` model) while blocking from `POST /datasources` and the UI any addition of vector RAG sources (`source_nature != 'SOURCE_CODE'`) per the `AD-8` / `AD-16` / `AD-24` amendment.

---

### Story 25.1: Automatic Personal Space Provisioning (`PRIVATE_USER` PG18), Unified Onboarding Guide & Enabling `My Processes`

As a User / Platform Administrator (`Thomas`, `Claire`, `Lucas`),
I want to automatically and idempotently receive a **private Personal Space** (`visibility_mode = 'CONFIDENTIAL_RESTRICTED'` in SQL + `settings_jsonb.ui_visibility_mode = 'PRIVATE_USER'` + `settings_jsonb.personal_owner_user_id`) upon Day 0 1st Admin initialization, IAM account creation, or my first login (while preserving `0` workspaces after `pnpm db:reset` as long as `0` users exist), have a **unified Onboarding Guide** with `6` milestones (including `4. First Team Space`, with green checkmarks and arrows vertically aligned close to the text, non-collapsible while `< 6/6`), and see **`My Processes`** enabled as soon as `1` AI model is configured,
So that every user immediately has an isolated personal space in PG18 without inter-admin leakage, onboarding progress remains clear and stable until `6/6`, and process creation/execution starts with the very first `chat` model (`AD-16` amended Epic 25, `AD-21`).

**Dependencies:** Epic 24 closure (`epic-24: done`), `AD-16` Epic 25 amendment.
**CAPs covered:** `CAP-004`, `CAP-005`, `CAP-061`, `CAP-067`, `CAP-020`.
**Impacted files:** `packages/orcia-core/src/orcia_core/bootstrap/`, `packages/orcia-core/src/orcia_core/permissions/`, `apps/api/src/orcia_api/routers/bootstrap.py`, `apps/api/src/orcia_api/routers/bootstrap_accostage.py`, `apps/api/src/orcia_api/routers/org_and_workspaces.py`, `apps/web/src/components/platformSetupAccostage.ts`, `apps/web/src/components/platformSetupWorkspaces.ts`, `apps/web/src/features/cockpit/PlatformOnboardingChecklistCard.tsx`, `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx`, `apps/web/src/components/ShellContainer.tsx`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/25-1-espace-personnel-auto-pg18-accostage-unifie-et-degrisage-processus-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** a database reset to Day 0 via `pnpm db:reset` (`0` users in PG18)
**When** no administrator account has been created yet, and then the 1st `PLATFORM_ADMIN` initializes (or a new user is created via IAM / performs their first login)
**Then** prior to creating the 1st admin the `workspaces` table contains strictly `0` rows, and then upon initialization / IAM creation / first login a single private Personal Space is transactionally and idempotently provisioned in PostgreSQL 18 (`visibility_mode = 'CONFIDENTIAL_RESTRICTED'`, `settings_jsonb.ui_visibility_mode = 'PRIVATE_USER'`, `settings_jsonb.personal_owner_user_id = <user_id>`), strictly accessible to its owner (zero implicit access by another `PLATFORM_ADMIN`).

**Given** a logged-in user on `/cockpit` with fewer than `6/6` onboarding milestones completed and `1` active `chat` AI model configured
**When** they inspect the unified Onboarding Guide and the navigation sidebar
**Then** the Onboarding Guide displays the `6` milestones including `4. First Team Space`, its green checkmarks and action arrows are vertically aligned right next to the text, the block remains **non-collapsible** while completion is `< 6/6`, and the **`My Processes`** entry is immediately enabled and navigable as soon as `1` AI model is active (without waiting for a second model or an embedding model).

---

### Story 25.2: 9-Entry Shell (`My Organization` & 5-Tab `Administration`), TopBar `[O] ORCIA › Screen`, Single Space Switcher & Removal of `ⓘ` / `Active context`

As a UX Designer (`Sally`) & Authenticated User (`Claire`, `Marc`, `Lucas`, `Thomas`),
I want to navigate via a **9-fixed-entry** sidebar (including **`My Organization`** under `My Spaces` visible to all authenticated users — read-only for regular members, edit/invite gated by `can_*` for Leads/Admins — and renaming `Settings` to **`Administration`** strictly reserved for `PLATFORM_ADMIN` / `SECOPS` with `5` tabs: `Accounts & Permissions`, `Authentication`, `AI Models`, `Connectors`, `Domain Packs`), click **`[O] ORCIA › <Screen>`** at the top-left of `TopHeaderBar` to return to `/cockpit` (zero duplicate `[O] ORCIA` in the Sidebar), switch via a **single `Active Space` selector** grouped (`Personal` + `Team / BU`) wired across all screens, and benefit from headers free of floating `ⓘ` icons and `Active context` badge,
So that the information architecture is consistent across the Sidebar, `TopHeaderBar`, and all business screens with zero duplicate selectors or visual clutter (`DESIGN.md`, `EXPERIENCE.md`).

**Dependencies:** Depends on `Story 25.1` (Personal Space available in the `Personal` group of the switcher).
**CAPs covered:** `CAP-058`, `CAP-060`, `CAP-064`, `CAP-067`, `CAP-203`.
**Impacted files:** `packages/ui/src/primitives/FourZoneDirectionCShell.tsx`, `packages/ui/src/primitives/FourZoneSidebarRail.tsx`, `packages/ui/src/shell/AppShellTopbar.tsx`, `packages/ui/src/shell/GlobalSidebar.tsx`, `packages/ui/src/shell/ScopeSwitcher.tsx`, `apps/web/src/components/ShellContainer.tsx`, `apps/web/src/components/shellPresets.ts`, `apps/web/src/components/shellBreadcrumbAndScope.ts`, `apps/web/src/i18n/locales/{fr,en}.ts`, `apps/web/src/features/admin/`, `apps/web/src/features/organization/`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/25-2-coquille-9-entrees-mon-organisation-administration-topbar-orcia-et-selecteur-espace-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** an authenticated user (regular member, Lead, or `PLATFORM_ADMIN` / `SECOPS`) on the Desktop application
**When** they inspect the left sidebar and `TopHeaderBar` on `/cockpit`, `/assistant`, `/processes`, `/agents`, `/spaces`, `/organization`, `/finops`, and `/settings`
**Then** the Sidebar displays exactly **`9` fixed entries** (`Cockpit`, `My Assistant`, `My Processes`, `My Agents`, `My Spaces`, `My Organization`, `FinOps`, `Administration`, `Help`), `My Organization` (`/organization`) is accessible to all authenticated users (read-only org chart for a regular member, with edit/invite actions gated by `can_*` for Leads/Admins), `Administration` is visible only for `PLATFORM_ADMIN` / `SECOPS` with strictly **`5` tabs** (`Accounts & Permissions`, `Authentication`, `AI Models`, `Connectors`, `Domain Packs`), `TopHeaderBar` displays at the top-left the clickable logo **`[O] ORCIA › <Screen>`** returning to `/cockpit`, and zero duplicate `[O] ORCIA` appears in the Sidebar.

**Given** the single `Active Space` selector at the top of the Sidebar and main card headers of business screens
**When** the user switches spaces (between `Personal` and `Team / BU`) and navigates between `Cockpit`, `My Assistant`, `My Processes`, `My Agents`, `My Spaces`, and `FinOps`
**Then** a single grouped space selector (`Personal` + `Team / BU`) replaces the old stacked dual selector, the selected space remains synced and active across `100%` of the 6 target screens (surviving `F5`), no floating `ⓘ` icon appears in main card headers (help being driven by `? Help` in `TopHeaderBar`), and no `Active context` / `Contexte actif` badge is rendered.

---

### Story 25.3: Day 0 Cockpit Restraint, Purge of RAM Demo Run (`marc.lead@orcia.io`) & Removal of Empty Waiting Blocks

As an Architect (`Winston`) & UX Designer (`Sally`),
I want to permanently purge the RAM demo run (`marc.lead@orcia.io`) and the `DEFAULT_ARBITRATION_OPTIONS` constant, remove the `"No pending decisions"` banner, the `"Quick access to My Assistant"` quick prompt, and the `"Active context"` badge from the `Cockpit`, and display anchor or arbitration cards only when a real action is actually pending in PostgreSQL 18,
So that the `Cockpit` strictly respects Day 0 restraint (`<= 3` blocks, zero fictional RAM data) while immediately showing real human decisions persisted in PG18 (`AD-17`, `DESIGN.md`, `EXPERIENCE.md`).

**Dependencies:** Parallelizable after `Story 25.1` (coordinated with `Story 25.2` on the `Cockpit`).
**CAPs covered:** `CAP-005`, `CAP-023`, `CAP-060`, `CAP-100`.
**Impacted files:** `apps/web/src/features/cockpit/index.tsx`, `apps/web/src/features/cockpit/cockpitGovernanceHelpers.ts`, `apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx`, `apps/web/src/features/cockpit/CockpitRunsSection.tsx`, `apps/web/src/features/cockpit/useCockpitGovernanceController.ts`, `packages/ui/src/primitives/StreamlinedCockpitView.tsx`, `packages/ui/src/primitives/CockpitDecisionsCard.tsx`, `packages/ui/src/primitives/CockpitOrientationCards.tsx`, `apps/web/src/i18n/locales/{fr,en}.ts`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/25-3-sobriete-cockpit-jour0-purge-run-demo-ram-et-retrait-blocs-attente-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** the source code `apps/web/src/**` and `packages/ui/src/**` audited after purge and restart on a Day 0 database
**When** a user opens `/cockpit` with `0` runs / arbitrations in PG18
**Then** zero references to `marc.lead@orcia.io` or `DEFAULT_ARBITRATION_OPTIONS` exist in production code, the `"No pending decisions"` banner, the `"Quick access to My Assistant"` prompt block, and the `"Active context"` badge are never rendered on `/cockpit`, and no dummy human anchor or arbitration card is displayed as long as no real action is pending in PostgreSQL 18.

**Given** a real execution persisted in PostgreSQL 18 requiring human anchoring (`human_authored_required`) or arbitration (`WAITING_FOR_HUMAN_ARBITRATION`) on the active space
**When** the user opens `/cockpit`
**Then** the anchor or arbitration card corresponding to the real PG18 record is displayed within the restraint limit (`<= 3` blocks) and disappears once handled or resolved in the database.

---

### Story 25.4: AI Models Hub — Reliable PG18 Deletion without RAM Fallback (`settingsAiModelsFallback.ts`), Unified `<OrciaSpinner />`, Local Error & Reindexing Hiding

As a Platform Administrator (`Thomas`) & Tech Lead (`Amelia`),
I want to remove all RAM memory fallback (`settingsAiModelsFallback.ts`) on the AI Models Hub so that addition and deletion are `100%` reliable in PostgreSQL 18 (with immediate propagation to `F5` and real state), unify loading states on `<OrciaSpinner />`, display any test/connection error or timeout localized directly beneath the affected model card, and hide the vector reindexing block as long as `0` documents are indexed,
So that AI model management in `Administration › AI Models` (`/settings/ai-models`) faithfully reflects PostgreSQL 18 with zero fake RAM success or visual noise (`AD-24`, `AD-17`).

**Dependencies:** Parallelizable with `Story 25.2` and `Story 25.3`.
**CAPs covered:** `CAP-053`, `CAP-100`, `CAP-190`.
**Impacted files:** `apps/web/src/features/admin/ai-models/AiModelConfigModal.tsx`, `apps/web/src/features/admin/ai-models/AiModelDeleteDialog.tsx`, `apps/web/src/features/admin/ai-models/AiModelsMasterTable.tsx`, `apps/web/src/features/admin/ai-models/AiModelReindexPanel.tsx`, `apps/web/src/features/admin/ai-models/aiModelsApiBridge.ts`, `apps/web/src/features/admin/ai-models/useAiModelConfigModalState.ts`, `apps/api/src/orcia_api/routers/ai_models_hub.py`, `apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py`, `packages/ui/src/primitives/`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/25-4-hub-modeles-ia-suppression-fiable-spinner-unifie-erreur-locale-et-masquage-reindexation-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** a logged-in administrator on `Administration › AI Models` (`/settings/ai-models`)
**When** they delete an existing AI model and reload the page (`F5`), and run a connection test causing a timeout or provider error (`401`/`404`/`5xx`)
**Then** the deleted model is genuinely deleted in PostgreSQL 18 without any recourse to `settingsAiModelsFallback.ts` (absent from bundle/runtime) and does not reappear after `F5`, the in-progress action displays the unified `<OrciaSpinner />` component, and the error or timeout message displays localized directly under the tested model's card/row (`[role="alert"]`) without clearing the state of other models.

**Given** an environment with `0` indexed documents in `kb_documents` / `kb_chunks` in PostgreSQL 18
**When** the administrator visits `Administration › AI Models` (including after configuring or changing the embedding model)
**Then** the vector reindexing block/panel remains strictly hidden while `0` indexed documents exist in the database, and appears only when `>= 1` indexed document requires reindexing.

---

### Story 25.5: Decoupling `My Assistant` Without an Embedding Model, Targeted RAG Sources Blocking (`POST /datasources` + UI) & Epic 25 Closure

As a User (`Lucas`, `Hélène`), Architect (`Winston`) & Tech Lead (`Amelia`),
I want to make **`My Assistant`** immediately usable as soon as at least `1` active `chat` model is configured — even without an active GLOBAL `embedding` model (`AssistantHarness` in direct conversational mode + Role/Hat + SQL Glossary/Ontology without querying `pgvector`, with a non-blocking UI indicator signaling document search inactivity) —, enforce **`HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL`** blocking upon addition (`POST /datasources`), sync, and UI for any RAG source (`source_nature != 'SOURCE_CODE'`) while preserving `SOURCE_CODE` sources (embedding-free GitNexus AST), then close Epic 25 with `capabilities.yaml` update and `pnpm site:sync && pnpm site:check`,
So that users can chat with `My Assistant` as soon as a first `chat` LLM is configured without artificial friction, while maintaining a hard boundary against any degraded RAG ingestion (`AD-8`, `AD-16`, `AD-24` amended Epic 25).

**Dependencies:** Depends on `Stories 25.1`..`25.4`. Closes Epic 25.
**CAPs covered:** `CAP-011`, `CAP-022`, `CAP-074`, `CAP-075`, `CAP-076`, `CAP-180`, `CAP-190` (+ cross-cutting verification and `capabilities.yaml` closure).
**Impacted files:** `packages/orcia-core/src/orcia_core/orchestration/assistant_harness.py`, `packages/orcia-core/src/orcia_core/rag/`, `apps/api/src/orcia_api/routers/assistant.py`, `apps/api/src/orcia_api/routers/assistant_llm_bridge.py`, `apps/api/src/orcia_api/routers/workspace_datasources.py`, `apps/web/src/features/assistant/`, `apps/web/src/features/workspaces/sources/`, `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/sprint-status.yaml`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`.
**Tech Lead Report:** `docs/implementation-artifacts/tech-lead-reports/25-5-decouplage-assistant-sans-modele-semantique-blocage-sources-rag-et-cloture-epic-25-tech-lead-report.md`.

**Acceptance Criteria:**

**Given** an ORCIA instance with at least `1` active configured `chat` model and `0` active GLOBAL `embedding` models
**When** a user opens `/assistant` and sends a message to `My Assistant`
**Then** input and sending are not blocked, `AssistantHarness` responds in real SSE streaming leveraging direct conversational mode + Role/Hat + SQL Glossary/Ontology (without calling `pgvector`), and a non-blocking UI indicator informs the user that document search is inactive until a semantic indexing model is configured (with a link to `Administration › AI Models`).

**Given** an ORCIA instance with `0` active GLOBAL `embedding` models and a user attempting to add or sync a RAG document source (`source_nature != 'SOURCE_CODE'`) vs a `SOURCE_CODE` source
**When** the request is submitted via the UI (`My Spaces › Documents & Sources`) or the API (`POST /api/v1/workspaces/{workspace_id}/datasources` and sync endpoint)
**Then** adding or syncing a RAG source (`source_nature != 'SOURCE_CODE'`) is explicitly blocked in the UI (clear indication + redirect to `Administration › AI Models`) and rejected by the API with `HTTP 422 ERR_NO_ACTIVE_EMBEDDING_MODEL` (RFC 9457), whereas adding and syncing a `SOURCE_CODE` source (embedding-free GitNexus AST) succeed and remain persisted in PG18.

**Given** all `Stories 25.1`..`25.5` validated `100%` green across the 5 `AD-17` layers
**When** Epic 25 closure updates `docs/product/capabilities.yaml`, `docs/implementation-artifacts/sprint-status.yaml`, and runs `pnpm site:sync && pnpm site:check`
**Then** all Python checks (`ruff`, `mypy --strict`, `lint-imports`, `pytest --cov-fail-under=90`), TypeScript (`pnpm turbo run lint typecheck test`), `lint_spine.py` (`0 findings`), and `pnpm site:check` pass with zero errors, and `epic-25` transitions to `done`.

---
