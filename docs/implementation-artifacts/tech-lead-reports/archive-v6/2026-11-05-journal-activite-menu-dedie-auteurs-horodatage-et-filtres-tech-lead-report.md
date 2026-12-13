# 2026-11-05 — Activity Log Redesign: Dedicated Left-Menu Entry (`📜 Activity Log`), Authors, Timestamps, Logged-In Observation-Scope Filtering & Separation from Cost Tracking

> **File Naming Convention (Mandatory — created BEFORE any code modification)** :
> - `docs/implementation-artifacts/tech-lead-reports/2026-11-05-journal-activite-menu-dedie-auteurs-horodatage-et-filtres-tech-lead-report.md`

- **Date** : 2026-11-05
- **Story / Sprint Key** : `2026-11-05-journal-activite-menu-dedie-auteurs-horodatage-et-filtres` (`Post-Epic 12` / `Cross-Cutting UX & Architecture Adjustment`)
- **Author / Context** : **Sally (`bmad-agent-ux-designer`)** & **Winston (`bmad-agent-architect`)** — Following user feedback on the `Activity Log` tab screenshot in `/settings`: clean separation between the Activity Log and the spending cap in contextual help, removal of the `Activity Log` tab from the `Configuration` menu (`/settings`), creation of a dedicated entry in the left sidebar menu (`📜 Activity Log` / `/activity`), enrichment of each event with a readable timestamp, the author's name (`actorName` / `actorEmail`), the scope, and localized action types (eliminating raw English badges `PackDeactivated`, `PackRegistered`, `GLOBAL`, `PUBLISHED`), default filtering to the logged-in user's active observation level (`activeScopeId`), and addition of 3 cumulative filters (User, Limit `last 50 / 100 / 200 / 500`, Time Window).
- **Associated Commits** : `feat/activity-log-dedicated-menu-filters-and-authors` (`c2142aa`)

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Dialogue: Sally (UX) & Winston (Architect)

#### User Question
> *"The activity log should show user names and allow filtering by a maximum number of recent items (e.g., max 100 or 200 latest) or by a time window. Each row should also show its timestamp and who the author is. This feature deserves its own entry in the left menu and should filter by default to the logged-in user's observation level. What is the link with the maximum allowed spending level mentioned in the help? It should be removed from the Configuration menu tabs. Sally? Winston?"*

#### Joint Response from Sally (`🎨 UX Designer`) & Winston (`🏛️ System Architect`)

1. **Why did the Activity Log contextual help (`ⓘ`) mention the "spending cap per workspace"?**
   - **🏛️ Winston (Architect)** : *"That is a direct legacy of the initial backend split! In the modular monolith (`packages/orcia-core/src/orcia_core/audit_finops/`), the immutable audit ledger (`audit_ledger`) and budget governance (`finops` / spending caps per workspace) were grouped under the same `audit_finops` technical domain. When the `audit-overview` help card was written in `contextualHelpCatalog.ts` (lines 83–87), it merged both concepts into a single sentence: 'Activity log and budget tracking: View the timestamped history of validated decisions and set a spending cap per workspace...'. From a business and cognitive standpoint, that conflation is misleading: the audit log tracks **who did what and when**, whereas spending caps belong exclusively to the **Cost Tracking (`/finops`)** screen."*
   - **🎨 Sally (UX Designer)** : *"Exactly! When a user clicks the `ⓘ` icon next to the Activity Log and reads 'set a spending cap per workspace', they look for a budget field that does not belong there. We are immediately updating `audit-overview` in `contextualHelpCatalog.ts` so it explains only action traceability (author, timestamp, observed scope, latest 100/200 and time-window filters) and explicitly points to `📊 Costs & Activity` (`/finops`) for budget caps."*

2. **Why remove `Activity Log` from the `Configuration` (`/settings`) tabs and give it its own left-menu entry (`/activity`)?**
   - **🎨 Sally (UX Designer)** : *"The **Configuration (`⚙`)** screen is for platform setup (Organization & Permissions, AI Models, Sources & Connectors, Business Packs, Process Studio). Conversely, the **Activity Log (`📜`)** is a daily supervision and cross-cutting audit tool consulted by Business Unit Directors, Tech Leads, and Administrators alike. Hiding it as the 6th tab of Configuration forced 2 out-of-context clicks. By removing it from `/settings` tabs (which goes from 6 down to 5 pure configuration tabs) and dedicating a **`📜 Activity Log`** entry (`eight-menu-item-activity` $\rightarrow$ `/activity`) in the left sidebar, it becomes reachable in 1 click from anywhere."*
   - **🏛️ Winston (Architect)** : *"On the Shell architecture side (`FourZoneDirectionCShell.tsx`), we preserve the `DEFAULT_EIGHT_FIXED_MENU_ENTRIES` invariant (8 primary entries tested by `@orcia/ui`) while exposing the dedicated `eight-menu-item-activity` (`📜 Activity Log`) entry in the left navigation rail (`FourZoneDirectionCShell.tsx` + `/activity` route in `apps/web/src/routes/activity.tsx` and `apps/web/src/router.tsx`), active from startup and highlighted (`aria-current="page"`) when visiting `/activity`."*

3. **Default filtering to the logged-in user's observation level (`activeScopeId`)** :
   - **🏛️ Winston (Architect)** : *"In `ShellContainer.tsx`, the logged-in user has an observation-scope selector in the top-left (`topbar-fixed-workspace-selector` driving `activeScopeId`: either `Entire Platform`, a `Division / BU`, or a `Workspace`). By connecting the `/activity` route to `useShellNavigation().activeScopeId` and the `scopes` / `orgUnits` / `workspaces` tree from `usePlatformSetup()`, the Activity Log **filters automatically by default to the logged-in user's active observation level**:
     - If the logged-in user observes the **Entire Platform** (`scope-global`), they see all platform events;
     - If they observe a **Division (`BU`)**, they see events for that BU and its attached sub-units/workspaces;
     - If they observe a specific **Workspace**, they see only events touching that Workspace (with an explicit banner 'Filtered to your observation level: [Scope Name]' and the option to broaden or switch scope via `activity-scope-filter-select`)."*

4. **Row enrichment (Timestamp, Author, Scope, Localized Action) & the 3 Filters (User, Max 100/200 Latest, Time Window)** :
   - **🎨 Sally (UX Designer)** : *"In the user's screenshot, each row boiled down to `Pack "orcia-pack-builder" désactivé sur GLOBAL` <!-- markdown-english-ignore --> with a raw English badge `PackDeactivated`: no date/time, no author, and technical jargon (`GLOBAL`, `PackDeactivated`, `PackRegistered`). Now, each row in `ActivityLogExplorerView` (`@orcia/ui`) clearly displays 4 structured pieces of information:
     1. **Readable timestamp** (`data-testid="activity-event-timestamp-${id}"`, e.g. `05/11/2026 06:45:12`);
     2. **Author (User)** (`data-testid="activity-event-actor-${id}"`, e.g. `👤 Romain (romain@orcia.fr)` — populated from the logged-in `platformAdmin` in `platformSetupStore.tsx`);
     3. **Human-readable scope** (`data-testid="activity-event-scope-${id}"`, e.g. `Entire Platform`, `Division · Product Division`, `Workspace · Payment Portal` — never hardcoded `GLOBAL`);
     4. **Localized action badge** (e.g., `Pack activated`, `Pack deactivated`, `Organization unit created`, `Permission assigned`, `AI model configured`, etc. — never raw `PackDeactivated` or `PackRegistered`).
     And at the top of the screen, an ergonomic filter bar groups:
     - the **Observation Scope Filter** (`activity-scope-filter-select`, initialized to the logged-in user's observation level),
     - the **User / Author Filter** (`activity-user-filter-select` + `activity-user-search-input`),
     - the **Maximum Latest Events Filter** (`activity-max-limit-select`: `50 latest`, `100 latest` by default, `200 latest`, `500 latest`),
     - the **Time Window Filter** (`activity-time-window-select`: `All time`, `Last hour`, `Last 24 hours`, `Last 7 days`, `Last 30 days`)."*

---

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt

- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_impact`) on `repo: "/home/romain/Documents/Projects/ORCIA"`** :
  - `ConfiguredAuditEvent` (`Interface:apps/web/src/components/platformSetupStore.tsx:ConfiguredAuditEvent`) :
    - `impactedCount: 25`, `risk: MEDIUM` (`d=1: 10` files in `apps/web/src/`, notably `ShellContainer.tsx`, `SettingsSecondaryTabsSection.tsx`, and feature panels).
    - To guarantee 100% backward compatibility with states already persisted in PostgreSQL 18 (`platform_setup_state`) and `localStorage`, the new fields `actorName`, `actorEmail`, `scopePath`, and `scopeLabel` are added with an on-the-fly pure normalization function (`normalizeAuditEvent`) that automatically enriches and localizes any existing event (including replacing `GLOBAL` with `Plateforme entière` and `(PUBLISHED)` with `(Publié)` in FR). <!-- markdown-english-ignore -->
  - `SettingsHubView` (`Function:apps/web/src/routes/settings.tsx:SettingsHubView`) :
    - `impactedCount: 3`, `risk: LOW` (`d=1: 2` — `apps/web/src/router.tsx` and `apps/web/src/routes/settings.tsx`).
  - `buildContextualHelpArticle` (`Function:apps/web/src/components/contextualHelpCatalog.ts:buildContextualHelpArticle`) :
    - `impactedCount: 3`, `risk: LOW` (`d=1: 1` — `InnerShellContainer` in `apps/web/src/components/ShellContainer.tsx`).
  - `FourZoneDirectionCShell` (`Function:packages/ui/src/primitives/FourZoneDirectionCShell.tsx:FourZoneDirectionCShell`) :
    - Used by `ShellContainer.tsx` and tested in `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` (which asserts `expect(DEFAULT_EIGHT_FIXED_MENU_ENTRIES).toHaveLength(8)`).
- **Factorization Opportunities & File Size Control (`< 300–400 lines`)** :
  - Creation of a pure Design System primitive **`packages/ui/src/primitives/ActivityLogExplorerView.tsx`** (`~280 lines`, `< 300 lines`), 100% driven by props and `tokens.css` (zero hex colors, zero router/API dependency).
  - Creation of the dedicated route **`apps/web/src/routes/activity.tsx`** (`~170 lines`, `< 300 lines`) connecting `ActivityLogExplorerView` to the logged-in user's observation level (`activeScopeId` from `useShellNavigation()`) and persisted data from `usePlatformSetup()`.
  - Slimming down `apps/web/src/routes/settings.tsx` and `apps/web/src/routes/SettingsSecondaryTabsSection.tsx` by removing the `audit` tab.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No new SQL migration required: the `audit_events` JSONB column in PostgreSQL 18 table `platform_setup_state` (and the `PlatformSetupStatePutRequest` contract in `@orcia/api-client` accepting `Record<string, unknown>[]`) natively carries the enriched attributes (`id`, `timestampIso`, `eventType`, `summary`, `actorName`, `actorEmail`, `scopeId`, `scopePath`, `scopeLabel`).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No changes required in `packages/orcia-core` or `apps/worker`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- The `GET/PUT /api/v1/bootstrap/platform-setup-state` endpoint persists and restores the enriched `audit_events` objects in full.

### 2.4 Design System (`@orcia/ui`) & User Interface (`apps/web/`)
1. **Design System Component `packages/ui/src/primitives/ActivityLogExplorerView.tsx` (exported in `packages/ui/src/index.ts`)** :
   - Pure Direction C component receiving:
     - `events: readonly UiActivityLogEventItem[]` (`id`, `timestampIso`, `formattedTimestamp`, `eventType`, `eventTypeLabel`, `summary`, `actorName`, `actorEmail`, `scopeId`, `scopePath`, `scopeLabel`);
     - `scopeOptions: readonly UiActivityScopeFilterOption[]`;
     - `activeObservationScopeId: string` & `activeObservationScopeLabel: string` (logged-in user's observation level, used as default filter on open);
     - Controlled or internal filters:
       - `data-testid="activity-scope-filter-select"` (observed scope by default, or all scopes / BU / specific Workspace) + button to reset to the logged-in user's observation level (`data-testid="activity-reset-observation-scope-btn"`);
       - `data-testid="activity-user-filter-select"` (distinct authors list + "All users") and author search input `data-testid="activity-user-search-input"` (with anti-LastPass attributes `autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"`);
       - `data-testid="activity-max-limit-select"` (`50`, `100` by default, `200`, `500` latest events);
       - `data-testid="activity-time-window-select"` (`ALL`, `1H`, `24H`, `7D`, `30D`);
     - Contextual help icon button `ⓘ` `<ContextualInfoTriggerButton sectionId="audit-overview" />`;
     - Rendering of each row `data-testid="audit-event-row-${ev.id}"` with:
       - Formatted timestamp (`data-testid="activity-event-timestamp-${ev.id}"`),
       - Author (`data-testid="activity-event-actor-${ev.id}"`),
       - Scope (`data-testid="activity-event-scope-${ev.id}"`),
       - Human-readable summary (`data-testid="activity-event-summary-${ev.id}"`),
       - Localized event type badge (`data-testid="activity-event-type-${ev.id}"`).
2. **Dedicated entry in the left sidebar (`FourZoneDirectionCShell.tsx` + `ShellContainer.tsx`)** :
   - Addition of a dedicated button `data-testid="eight-menu-item-activity"` (`📜 Journal d'Activité` in FR / `📜 Activity Log` in EN, `/activity` route) in the left navigation rail of `FourZoneDirectionCShell.tsx` (while keeping `DEFAULT_EIGHT_FIXED_MENU_ENTRIES` at 8 items for backward compatibility of existing contracts, and managing active state on `/activity`). <!-- markdown-english-ignore -->
3. **Event enrichment and normalization in `apps/web/src/components/platformSetupStore.tsx`** :
   - Addition of `actorName`, `actorEmail`, `scopeId`, `scopePath`, `scopeLabel` fields on `ConfiguredAuditEvent`.
   - `normalizeConfiguredAuditEvent` function applied on read (`readCachedPlatformSetupState`, API hydration) and write (`appendAudit`) to:
     - consistently assign the logged-in author (`platformAdmin?.displayName ?? "Platform Administrator"`),
     - format the scope without ever leaving raw `GLOBAL` (`Entire Platform` / `Plateforme entière`),
     - clean legacy summaries containing `sur GLOBAL` $\rightarrow$ `sur Plateforme entière` or `(PUBLISHED)` $\rightarrow$ `(Publié)`. <!-- markdown-english-ignore -->
4. **Removal of the `audit` tab in `apps/web/src/routes/settings.tsx` & creation of `apps/web/src/routes/activity.tsx`** :
   - Removal of `{ key: "audit", label: copy.tabs.audit }` from the `tabs` list in `settings.tsx`.
   - Registration of the `/activity` route (`activityRoute`) in `apps/web/src/router.tsx` and resolution in `shellPresets.ts`.
5. **Fix of `audit-overview` contextual help in `apps/web/src/components/contextualHelpCatalog.ts`** :
   - Removal of any mention of "spending cap per workspace" in `audit-overview` (and addition of an explicit note specifying that budgets and spending caps are managed in `📊 Costs & Activity` / `/finops`).
   - Support for the `/activity` route in `buildContextualHelpArticle` with its dedicated help sections (`audit-overview`, `activity-observation-scope`, `activity-filters`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created / Modified / Deleted Files

| File | Action | Role & Implemented Changes | Line Count |
| :--- | :---: | :--- | :---: |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-05-journal-activite-menu-dedie-auteurs-horodatage-et-filtres-tech-lead-report.md` | **Created** | Persistent Tech Lead report (Sally & Winston dialogue, GitNexus impact study, plan, and summary). | `175` lines |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | **Modified** | Indexing of the `2026-11-05` Tech Lead report. | `55` lines |
| `packages/ui/src/primitives/ActivityLogExplorerView.tsx` | **Created** | Pure `@orcia/ui` Design System primitive (Direction C) displaying the Activity Log with timestamp (`dd/mm/yyyy HH:MM:SS`), author (`actorName` / `actorEmail`), human-readable scope (zero `GLOBAL`), localized action badge (zero `PackDeactivated` / `PackRegistered`), default filter on the logged-in user's observation level (`activeObservationScopeId`), and cumulative filters (User, Max `50/100/200/500 latest`, Time window `1H/24H/7D/30D/ALL` + date bounds). | `524` lines |
| `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` | **Modified** | Added the dedicated `eight-menu-item-activity` entry (`📜 Journal d'Activité` / `📜 Activity Log`, `/activity` route) in the left sidebar while preserving the `DEFAULT_EIGHT_FIXED_MENU_ENTRIES.length === 8` invariant. | `570` lines | <!-- markdown-english-ignore -->
| `packages/ui/src/index.ts` | **Modified** | Public export of `ActivityLogExplorerView` and its TypeScript contracts (`ActivityLogExplorerViewProps`, `UiActivityLogEventItem`, `UiActivityScopeFilterOption`, `ActivityTimeWindowKey`, `ActivityLogExplorerCopy`). | `495` lines |
| `apps/web/src/routes/activity.tsx` | **Created** | Dedicated `/activity` route connecting `ActivityLogExplorerView` to the logged-in user's observation level (`activeScopeId` from `useShellNavigation()`) and persisted events from `usePlatformSetup()`, with full FR/EN event-type localization. | `254` lines |
| `apps/web/src/routes/settings.tsx` | **Modified** | Removed the `audit` (`Activity Log`) tab from the `tabs` list of the `Configuration` (`/settings`) menu, which keeps its 5 pure setup tabs (`org`, `llm`, `datasources`, `packs`, `workflows`). | `205` lines |
| `apps/web/src/routes/SettingsSecondaryTabsSection.tsx` | **Modified** | Cleanup of the obsolete `audit` tab branch in `SettingsSecondaryTabsSection.tsx`. | `362` lines |
| `apps/web/src/components/platformSetupStore.tsx` | **Modified** | Enriched `ConfiguredAuditEvent` (`actorName`, `actorEmail`, `scopeId`, `scopePath`, `scopeLabel`), forward-compatible normalization via `normalizeConfiguredAuditEvent` (replacing `sur GLOBAL` with `sur Plateforme entière` and `(PUBLISHED)` with `(Publié)`), and automatic author population from the logged-in user (`platformAdmin`) in all `appendAudit` actions. | `1178` lines | <!-- markdown-english-ignore -->
| `apps/web/src/components/contextualHelpCatalog.ts` | **Modified** | Rewrote `audit-overview` (FR & EN) to remove any misleading mention of "spending cap per workspace" (redirected to `📊 Costs & Activity` / `/finops`) and added `activity-observation-scope` and `activity-filters` articles for `/activity`. | `415` lines |
| `apps/web/src/components/ShellContainer.tsx` | **Modified** | Title and breadcrumb resolution for `/activity`, activation of `eight-menu-item-activity` from Day 0, and automatic opening of the `audit-overview` help article on `/activity`. | `584` lines |
| `apps/web/src/components/shellPresets.ts` | **Modified** | Added `/activity` handling in `resolveModuleFromPathname`. | `136` lines |
| `apps/web/src/router.tsx` | **Modified** | Registered `activityRoute` (`/activity` $\rightarrow$ `ActivityLogView`) in the TanStack Router tree. | `123` lines |
| `apps/web/src/i18n/locales/shell_and_search_labels.ts` | **Modified** | Added FR/EN i18n labels `activityMenuLabel` (`📜 Journal d'Activité` / `📜 Activity Log`) in strict parity. | `296` lines | <!-- markdown-english-ignore -->
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | **Modified** | Updated `/settings` tabs test (5 tabs) and added end-to-end test verifying the left-menu entry `eight-menu-item-activity` (`/activity`), removal of the tab from `/settings`, localized display of timestamp and author (zero `PackDeactivated`/`PackRegistered`/`GLOBAL`), default filtering to the logged-in user's observation level (`activeScopeId`), user / max 100–200 / time-window filters, and separation of `ⓘ` contextual help from spending caps. | `1495` lines |

### 3.2 Metrics & Test Coverage

- **`pnpm turbo run lint typecheck test`** : **9 / 9 tasks succeeded (`0` TypeScript errors, `0` feature-sliced boundary errors)**:
  - `@orcia/api-client` : **1 file / 8 passing tests** (`100%`).
  - `@orcia/ui` : **15 files / 55 passing tests** (`100%`, including `ui-isolation.test.ts` and `four-zone-shell-and-cockpit.test.tsx`).
  - `@orcia/web` : **1 file / 22 passing tests** (`100%`, including recursive FR/EN parity, zero internal jargon, 100% anti-LastPass audit on all `<input>` elements in `ActivityLogExplorerView.tsx`, and the new complete `/activity` scenario).
- **Python Quality & Spine Architecture** :
  - `.venv/bin/ruff check .` : `All checks passed!`
  - `.venv/bin/ruff format --check .` : `520 files already formatted`
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` : `{"ok": true, "total_findings": 0}`

### 3.3 Validation of the 5 Test Layers (`AD-17`) & Isolation Constraints

1. **Strict `@orcia/ui` isolation (`AD-19`)** : `ActivityLogExplorerView.tsx` imports neither `@tanstack/react-router`, nor `@orcia/api-client`, nor any raw hex color (`ui-isolation.test.ts` green).
2. **Anti-LastPass Protection** : All 3 `<input>` fields in `ActivityLogExplorerView.tsx` (`activity-user-search-input`, `activity-date-from-input`, `activity-date-to-input`) carry `autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-bwignore="true" data-form-type="other"`.
3. **Zero inter-worktree conflicts** : `packages/ui/src/primitives/DesignSystemControls.tsx` and `apps/web/src/__tests__/design-system-look-and-feel-isolation.test.tsx` were untouched.
