## Epic 5: Real-Time Notification Center (`< 500ms`), Multi-Run Supervision, Multi-Level Unified Workspace Control Center (`/workspaces`) & Mobile Companion Experience

Enable Platform Administrators (`Karim UJ-9`), BU Directors (`Claire UJ-8`), Team Leads (`Marc UJ-5`), and Multi-Project Contributors (`Nadia UJ-4`) to triage their personal and team notifications in **🔔 2. Inbox & My Runs**, atomically *Claim* a team notification with a real-time presence lock (`< 500ms` via SSE), simultaneously supervise multiple *Workflow Runs* with strict separation between *Read-Only (`READ_ONLY_OBSERVER`)* and *Contributor (`CONTRIBUTOR_ACTION_REQUIRED`)*, control and administer in a consolidated way (*Roll-up* & *Drill-down* via the **`⌘W`** scope selector) all *Workspaces, Workflow Run Instances, Sources (`N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://`), Agents/Workflows/Overrides, and Teams* from the **Multi-Level Unified Control Center (`/workspaces` & `/workspaces/[workspaceId]` with 4 tabs)**, drive the interface via keyboard (`⌘K`, `⌘W`, `g c`..`g w`, `Alt + ↑/↓`), and handle urgent arbitrations and approvals on the go through the WCAG 2.2 AA compliant 3-tab **Mobile Companion** interface.

### Story 5.1: Unified Notification Center (Individual & Team), Atomic Claim (`Claim`) & `< 500 ms` SSE Presence Lock

As a Product Manager or Multi-Project Lead (`Nadia, UJ-4`),
I want to view my personal and team notifications in a unified inbox, filter them by scope/type, and atomically `Claim` a team notification with `< 500 ms` SSE broadcast,
So that two members of the same team never duplicate work or submit conflicting validations on the same step (`FR-2`, `AD-4`, `AD-19`, `UX-DR9`, `UX-DR11`, `NFR-PERF-2`).

**Acceptance Criteria:**

**Given** the Alembic migration creating `task_notifications` (referencing `step_execution_id`, `target_team_id`, `target_user_id`, `claimed_by_user_id`), the Outbox subscriber `notifications` consuming `domain_events_outbox` (`AD-19`), and the SSE broker `/api/v1/events/stream` connected to Redis Pub/Sub `channel:workspace:{ws_id}`
**When** a step requires human action (*Human Gate*, *Human Arbitration*, *Human Challenge*, *Permission / Staleness Alert*)
**Then** the notification appears immediately in **🔔 2. Inbox & My Runs** (`g i`, `apps/web/src/features/inbox/`), filterable by scope (*Assigned to me*, *Assigned to my team*) and by type, and increments the amber counter badge on the Sidebar (`FR-2`, `UX-DR2`).

**Given** a team notification displaying the **`Presence & Claim Pill` (`presence-claim-pill`, `UX-DR9`)** component to two concurrently connected teammates (`Nadia` and `Thomas`)
**When** `Nadia` clicks `Claim` (`POST /api/v1/tasks/{task_id}/claim` or `POST /api/v1/runs/{run_id}/steps/{step_id}/claim`)
**Then** the API acquires the atomic Redis lock `SET lock:step:{step_execution_id} {user_id} NX EX 900`, persists `claimed_by_user_id` in the database, and publishes `task.claim.locked` on Redis Pub/Sub (`AD-4`)
**And** in `< 500 ms` (`NFR-PERF-2`), `Nadia`'s UI displays `🔒 Claimed by you` and `Thomas`'s transitions to state `CLAIMED_BY_PEER` (`85%` opacity, emerald pill `🔒 In progress: Nadia`, with *Force Unclaim* available after 15 minutes of inactivity, `UX-DR9`, `UX-DR11`)
**And** `lint-imports` passes with `0` violations and integration tests (`testcontainers` Redis + PG18 under concurrency) and multi-browser E2E tests (`@playwright/test` with 2 simultaneous contexts) validate lock atomicity and `< 500 ms` latency (`AD-17`, `AD-19`).

**Given** `Story 3.2f` delivered and action `DEC-CONC-01` (Amendment A2, `AD-4`)
**When** two concurrent *Runs* attempt to write to the same shared resource (same `resource_uri`)
**Then** only one obtains the `ResourceLeasePort` lease (PostgreSQL `resource_leases` lease + monotonic fencing token), any write bearing a stale token is rejected by the connector, multi-resource acquisition follows canonical `resource_uri` ordering, and a parent-child (`SUB_WORKFLOW`) cyclic wait is detected and broken by timeout (concurrency tests on `testcontainers` PG18).

### Story 5.2: Dynamic Multi-Run Supervision (`< 1 s`), Hierarchical Scope Selector (`⌘W`), Multi-Level Unified Workspace Control Center (`/workspaces` with 4 Tabs), `READ_ONLY_OBSERVER` (`HTTP 403`) vs. `CONTRIBUTOR_ACTION_REQUIRED` Separation & `⌘K` Palette

As a Platform Administrator (`Karim UJ-9`), BU Director (`Claire UJ-8`), Team Lead (`Marc UJ-5`), or Multi-Project Lead (`Nadia UJ-4`),
I want to simultaneously supervise my active Workflow Runs distinguishing those awaiting action (`Contributor`) from those followed in `Read-Only` mode, switch organizational scope (`🌐 Global Platform → 🏢 BU → 👥 Team → 🗂️ Workspace`) via `⌘W` to view and manage in a unified screen (`/workspaces` & `/workspaces/[workspaceId]` with 4 tabs) all run instances, dedicated/shared sources (`N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://`), agents/workflows/overrides, and teams according to my hierarchy level, switch between two Runs in `< 1 s` via the `⌘K` palette, and be protected with `HTTP 403` against any accidental mutation in Observer mode,
So that I can steer an isolated Workspace, a Team, an entire BU, or the Global Platform alike without ever interfering by mistake in a step not assigned to me (`FR-1`, `FR-3`, `AD-4`, `AD-14`, `AD-19`, `UX-DR2`, `UX-DR11`, `UX-DR13`, `NFR-PERF-1`).

**Acceptance Criteria:**

**Given** a user viewing **🔔 2. Inbox & My Runs** or opening the universal command palette **`⌘K` / `Ctrl+K` (`UX-DR13`)**
**When** they inspect their *Workflow Runs* or search for a Run / Workspace / Ontology concept / Catalog item
**Then** the view clearly splits Runs into **Actions Required (`CONTRIBUTOR_ACTION_REQUIRED`)** at the top and **Following (`READ_ONLY_OBSERVER`)** at the bottom (`FR-3`), keyboard shortcuts (`g c`, `g i`, `g f`, `g o`, `g g`, `g a`, `g s`, `g w`, `[`, `]`, `Alt + ↑/↓`) are active, and clicking a Run loads its full context into the Cockpit in `< 1 s` (`NFR-PERF-1`).

**Given** an authorized user (`PLATFORM_ADMIN`, `BU_DIRECTOR`, `TEAM_LEAD`, or Contributor) using the **Hierarchical Scope Selector (`⌘W` / `Ctrl+W`, `UX-DR2`, `UX-DR13`)** at the top of the Sidebar and opening the **Unified Workspace Control Center (`/workspaces` or `/workspaces/$workspaceId` under `TanStack Router v1`, `apps/web/src/features/workspaces/`, `g w`)**
**When** they select a scale (`🌐 Global Platform`, `🏢 BU / Tribe`, `👥 Team / Sub-Team`, or `🗂️ Solution Workspace`) and navigate across the **4 fractal tabs** (`GET /api/v1/control-center/overview?scope_type=GLOBAL|BU|TEAM|WORKSPACE&scope_id={id}`)
**Then** the screen dynamically consolidates via SQL *Roll-up* (`WITH RECURSIVE org_tree`) and supports 1-click *Drill-down* across:
- **Tab 1 (`▶️ Workflow Run Instances & Artifacts`)**: real-time (SSE) list of *Workflow Runs* in the filtered scope (status, current step, `Coaching` vs. `Fast-Path` mode, *Claim* lock, required actions, consumed budget, and launching a new Run or *Replay*);
- **Tab 2 (`🔌 Dedicated & Shared Sources`)**: all sources attached to the scope's Workspaces and Teams (`N × git://`, `N × jira://`, `N × confluence://`, `db://`, `nexus://` from `workspace_datasources`), their indexing status in the *Tripartite Graph*, `[STALE_WARNING]` alerts, the `+ Attach source` (`init-datasource`) button, and the 5-step **`<GuidanceDrawer />`** methodological drawer;
- **Tab 3 (`🤖 Workflows, Agents & 4-Level Overrides`)**: active *Workflows* and *Agents* with `@xyflow/react` preview, the declarative override inspector (`1. Base -> 2. TEAM -> 3. Solution WORKSPACE -> 4. USER`), and the `ARCHITECTURE-SPINE.md` contract;
- **Tab 4 (`👥 Teams, Members & Governance`)**: `org_units` tree, attached *Workspaces / Products* qualified by their lifecycle phase **`RUN | BUILD | MIGRATION`** (`<ProductLifecycleCard />`, dynamically adapting suggested workflows), invited members (`init-user`), Gate delegations, and visibility policy (`STANDARD` vs. `CONFIDENTIAL_RESTRICTED`, where `PLATFORM_ADMIN` retains technical/FinOps supervision of `CONFIDENTIAL_RESTRICTED` spaces without exposing their *Blackboard* business payloads unless explicitly authorized).

**Given** a user opening a *Workflow Run* with `READ_ONLY_OBSERVER` status (including a BU Director or parent team Lead in *Roll-up* supervision, or a step locked by a peer `CLAIMED_BY_PEER`)
**When** the Cockpit renders the Run or a `POST/PUT/PATCH/DELETE` step/artifact/Gate mutation request is sent to the API
**Then** the UI displays the top banner `👁️ Read-Only Mode — You are following this Workflow Run as an Observer` (`UX-DR11`) and disables all edit, arbitration, and Gate approval buttons
**And** the `RunAccessGuard` FastAPI middleware checks in $O(1)$ the role and ownership of `lock:step:{step_execution_id}` and rejects any mutation attempt with `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` (`FR-3`, `AD-4`)
**And** `lint-imports` passes with `0` violations and unit (`pytest` on `RunAccessGuard` and recursive `control-center/overview` aggregation, `Vitest` on the `⌘K` palette, `⌘W` selector, and 4 `/workspaces` tabs), integration (`testcontainers` PG18 + Redis), and E2E (`Playwright`) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).

### Story 5.3: 3-Breakpoint Responsive Experience, Restricted Mobile Companion Interface (3 Tabs) & WCAG 2.2 AA Accessibility Compliance

As a Mobile Contributor or Reviewer (`Nadia UJ-4`, `Hélène UJ-1`),
I want to use ORCIA on Desktop (`>= 1280px`), Laptop (`768px - 1279px`), and Smartphone (`< 768px`) via the dedicated 3-tab Mobile Companion interface (`🔔 Inbox`, `💬 Arbitration/Chat`, `📄 Briefing`), with full WCAG 2.2 AA compliance,
So that I can unblock my team in under 10 minutes from my phone while being protected against heavy operations unsuitable for mobile (`UX-DR16`, `NFR-A11Y-1`, `NFR-TEST-1`).

**Acceptance Criteria:**

**Given** a user accessing `apps/web` from a **Mobile Companion (`< 768px`, e.g., `390x844`)** viewport (`UX-DR16`)
**When** the application adapts its layout
**Then** the 3-column grid is replaced by a single-column view driven by a 3-entry bottom tab bar (`🔔 Inbox`, `💬 Arbitration/Chat`, `📄 Briefing`) enabling notification triage and *Claim*, resolving *Human Arbitrations* (`arbitration-tiebreak-card`), reading the *Review Briefing (4 blocks)*, approving sections via chunked validation, and following Runs in *Read-Only* mode
**And** editing *Workflow-as-Code* YAML manifests, heavy co-editing of multi-page artifacts, and module *7. Administration* are explicitly blocked on mobile with the banner *"Feature reserved for Desktop"* (`UX-DR16`).

**Given** all Desktop, Laptop, and Mobile Companion surfaces of ORCIA
**When** an automated and keyboard accessibility audit is run (`NFR-A11Y-1`)
**Then** 100% of screens meet **WCAG 2.2 AA** contrast ratios, no critical state (*Human Anchor*, *Arbitration*, *Gate*, `[STALE_WARNING]`) uses color alone (always **Semantic Color + Dedicated Icon + Explicit Text Label**: `✍️ Human Anchor`, `⚖️ AI Arbitration`, `🛡️ Gate`, `🚨 Stale`), and `aria-live="polite"` regions announce new notifications, SSE *Claims*, and Assistant Agent streaming
**And** the `@playwright/test` E2E suite executes on Desktop (`1440x900`) and Mobile (`390x844`) viewports with $\ge 90\%$ UI component coverage.

### Story 5.4: Enriched Direction C Global Shell (Dual-Mode `/login` Screen, Collapsible Rail Mode, DBOS/Outbox Health Header & Scoped Anti-Empty-State Home)

As an Authenticated User or Platform Administrator (`Hélène UJ-1`, `Marc UJ-5`, `Karim UJ-9`),
I want a clear dual-mode `/login` screen (primary OIDC SSO + Argon2id/TOTP local administration accordion), a Sidebar collapsible into Rail Mode (`68px`, `[`) displaying the active Pack, a top bar exposing real-time engine health (`DBOS/PG18`, `Outbox DLQ`) and the active Sprint/Batch, and an Anti-Empty-State home dashboard (`/`) offering a prompt box scoped to authorized RAG sources along with an active Sprint widget with 1-click AI audit,
So that daily onboarding is immediate without blank pages or cognitive overload (Hick's Law) while keeping queried document scope and orchestrator health transparent (`FR-1`, `AD-15`, `AD-19`, `AD-21`, `UX-DR1`, `UX-DR2`).

**Acceptance Criteria:**

**Given** an unauthenticated user accessing a protected route of `apps/web`
**When** TanStack Router's `beforeLoad` guard intercepts navigation
**Then** it redirects to the dedicated **`/login`** route presenting as primary action the **Enterprise SSO (OIDC PKCE)** button and, in a secondary accordion collapsed by default (*"Local login / Backup administrator"*), the email + Argon2id password + 2FA TOTP form with typed RFC 9457 error handling (expired session, disabled account, OIDC failure) (`AD-15`, `AD-21`).

**Given** a signed-in user navigating the Direction C global shell (`AppShell`)
**When** they trigger the collapse button or `[` shortcut on the left Sidebar (`<CollapsibleAppRail />`) or inspect the header (`TopHeaderBar`)
**Then** the Sidebar smoothly toggles between expanded mode (`240px`) and **Rail Mode (`72px`)** (persisted state), displays in its footer the **active Business Pack** badge (`orcia-pack-sdlc`) and real-time pills (actions required, Outbox health), while the Header shows the Workspace/Pack selector coupled to the active Sprint/PI as well as `DBOS/PG18` and `Outbox` health pills (`AD-21`).

**Given** a user arriving on the home page `/`
**When** the Anti-Empty-State home dashboard renders
**Then** it displays the **`<SprintContextWidget />`** of the active Sprint/Batch equipped with the 1-click CTA *"Audit sprint / batch risks with AI"* as well as the **`<ScopedPromptBox />`** allowing explicit selection of the RAG source scope (filtered by the *Permission Broker*) and Cognitive Tier before sending a query to the Assistant Agent
**And** `lint-imports` passes with `0` violations and unit (`Vitest` on `<CollapsibleAppRail />`, `<SprintContextWidget />`, `<ScopedPromptBox />`, and `/login`) and E2E (`Playwright`) tests cover $\ge 90\%$ of the scope (`AD-17`, `AD-19`).
