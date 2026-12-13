---
title: "Multi-Epic Adjustment Proposal & Architecture / UX-UI Master Plan — Epic 8 (Settings Hub, 6-Verb Governance, Cognitive Routing) & EXEMPLE-Inspired Ergonomic Rework"
date: 2026-10-30
status: approved
authors:
  - "Winston (System Architect — bmad-agent-architect)"
  - "Sally (UX/UI Designer — bmad-ux)"
  - "John (Product Manager — bmad-prd)"
inputs:
  - docs/planning-artifacts/research/rework-from-exemple-2026-10-30.md
  - docs/planning-artifacts/research/epic-8-settings-hub-study.md
  - docs/planning-artifacts/research/config-hub-spec-readiness-audit-2026-10-28.md
related:
  - docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md
  - docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md
  - docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md
  - docs/planning-artifacts/epics.md
  - docs/implementation-artifacts/sprint-status.yaml
---

# Complementary Architecture, UX/UI Rework & Multi-Epic Adjustment Plan (Epics 5 to 8)

## 1. Executive Summary & Strategic Alignment

Following the full delivery of **Epics 1 to 4** (`AD-19` modular monolith foundation, `AD-20` Core/Pack separation, `DBOS Transact` durable engine on PostgreSQL 18, `domain_events_outbox` transactional bus, bimodal `Wasmtime`/`gVisor` sandbox, Agentic/Human Gates, and Staged Jira/MCP connector), three complementary studies highlighted structural needs for the remainder of the delivery plan:

1. **EXEMPLE Comparative Analysis (`rework-from-exemple-2026-10-30.md` — 20 reference screens)**:
   - **Global Shell & Anti-Empty-State Home (Screens 1, 2, 20)**: bimodal hybrid `/login` screen (primary OIDC SSO + local admin fallback), unified Header (Workspace/Pack selector coupled with active Sprint/PI, `DBOS`/`PG18`/`Outbox` health badges), left Sidebar collapsible into **Rail Mode (`68px`)**, home page guided by a **Prompt scoped to authorized RAG sources** and an **Active Sprint Widget** with 1-click AI audit CTA, and **Products / Spaces** cards qualified by lifecycle (`RUN`, `BUILD`, `MIGRATION`).
   - **Sources & Document Ingestion Guardrails (Screens 3, 4)**: 5-step methodological `<GuidanceDrawer />` side panel, `C0–C2` vs `C3` security classification, automatic PII detection with human arbitration modal (*Pseudonymize* via `PiiReversibleScrubber` / *Index as-is* / *Cancel*), empty scanned PDF linter (`0 char` fail-fast), and **1-click RAG Reciprocity Test** (*"Verify it responds"* with mandatory citation).
   - **Visual Workflow Studio & Lifecycle Governance (Screens 5 to 19)**:
     - **5 lifecycle tabs** (`Published`, `Drafts`, `Trash`, `Active Runs`, `Paused for Arbitration`) and immutability of published versions (`Edit` on `v1.0.0` automatically creates a `v1.1.0-draft` branch).
     - **Studio Top Governance Bar**: `Library`, `AI Pre-prompt` (`SHA-256`-versioned System Prompt), `Workflow Contract` (typed input parameters `{pi}` bound to the Ontology + mandatory deliverable Markdown sections verified by Deterministic Gate), `Triggers` (`DBOS` durable intervals + `domain_events_outbox` events), `▷ Test` (*What-If* sandbox dynamically generating the input form from the Contract), and `Publish`.
     - **Bimodal Node Ergonomics & Layer Inspector (`COUCHES · N`)**: immediate visual distinction between deterministic step (`Program Executor`) and agentic step (`Agent Executor` with LLM Tier selection + **Effort** level `Default | Fast | Balanced | Deep`), inter-step Gate icons on edges, **Layers Inspector (`COUCHES · N`)** on macro-steps (`SUB_WORKFLOW`) with on-the-fly enable/disable (`👁️ enabled: false -> SKIPPED`), deletion, reordering, and grouping into 3 zones (*Inputs*, *Capabilities*, *Deliverables*), plus per-step connector least privilege (`Read` vs `Write`).

2. **Epic 8 Scoping Study (`epic-8-settings-hub-study.md`)**:
   - **6-Verb Hierarchical RBAC/ABAC Authorization Model (`Story 8.1`)**: `create`, `read`, `update`, `delete`, **`execute`** (use a connector/model/workflow without reading its secrets), and **`grant`** (local delegation bounded to held rights, traced in `audit_ledger`), evaluated over the `Organization -> BU -> Team -> Workspace -> Pack -> Resource -> Action` tree with passive discovery by default (`🔒 Not authorized` + Outbox access request) and reserved columns for `ACTION_ITEM-8.1..8.3`.
   - **LLM Cognitive Abstraction, Effort Level & `auto` Routing (`Story 8.2`)**: full decoupling between workflows (which reference `inference_tier: simple | medium | complex | auto` and `effort: default | fast | balanced | deep`) and physical models configured in `/settings/ai-models`, with deterministic escalation replayable under DBOS (`inference_attempts`).
   - **`/settings/*` Shell, `<PermissionGuard>` & `<SecretField>` (`Story 8.3`)**, **Connectors Hub (`Story 8.4`)**, **Enriched Visual Studio & Packs Registry (`Story 8.5`)**, and **Anti-Blank-Page Durable Initialization Wizards (`Story 8.6`)**.

3. **Configuration Hub Specification Readiness Audit (`config-hub-spec-readiness-audit-2026-10-28.md` — `EPIC-08-CONFIG-HUB`)**:
   - Formalization of **`AD-21`** in `ARCHITECTURE-SPINE.md`: strict 3-tier storage separation (*Env/Infra*, *Versioned relational tables `platform_settings` with `ETag`/`If-Match` `412`*, *Write-only secrets via `SecretRef` + `SecretInput`/`SecretStatus`*), deterministic propagation semantics to running DBOS runs (*Pinned to `run-lock.json`*, *Checked at each step boundary*, *Checked at each costly LLM call*), `409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS` protection (*Drain* vs *Force*), anti-lockout invariants (`ERR_ADMIN_LOCKOUT_PREVENTED`), and bounded Outbox replay with `dry_run: true` by default.

---

## 2. Information Architecture, TanStack Router v1 Route Tree & ASCII Wireframes

### 2.1 Formal Route Tree (`apps/web/src/routes/`) & `beforeLoad` Guards

```text
apps/web/src/routes/
├── __root.tsx                              # RFC 9457 ErrorBoundary (trace_id), I18nProvider (FR/EN), ThemeProvider, SSE Provider
├── login.tsx                               # /login — Bimodal hybrid auth screen (primary OIDC SSO + local Argon2id/TOTP Admin fallback)
└── _authenticated.tsx                      # Active session guard + Direction C AppShell (TopHeaderBar + CollapsibleAppRail + AssistantDock + GuidanceDrawer)
    ├── index.tsx                           # / — Anti-Empty-State Home (Hero Greeting, SprintContextWidget + 1-click Audit CTA, ScopedPromptBox, Active Runs)
    ├── cockpit.tsx                         # /cockpit — Split-View Assistant Agent Chat + Dynamic Canvas (Violet Anchors, 4-block Briefing, Slicing)
    ├── inbox.tsx                           # /inbox — 🔔 Unified Notifications Inbox (Individual & Team, Claim < 500ms, Autonomous Runs Filter)
    ├── workspaces/
    │   ├── index.tsx                       # /workspaces — Multi-Level Unified Control Center (⌘W) & Products Grid (RUN | BUILD | MIGRATION)
    │   └── $workspaceId.tsx                # /workspaces/$workspaceId — 4 fractal Tabs (1. Runs, 2. Sources + GuidanceDrawer, 3. Workflows/Agents, 4. Teams)
    ├── studio/
    │   ├── index.tsx                       # /studio — 5-tab Workflows Hub (Published, Drafts, Trash, Active Runs, Paused)
    │   └── $workflowId.tsx                 # /studio/$workflowId — @xyflow/react Visual Editor + TopGovernanceBar (Pre-prompt, Contract, Triggers, Test, Publish) + COUCHES Inspector
    ├── catalog.tsx                         # /catalog — 📦 Federated Catalog (db://, git://, nexus://, confluence://, jira://)
    ├── ontology.tsx                        # /ontology — 🧬 4-Level Ontology & Tripartite Graph (Confluence ↔ Jira ↔ Git)
    ├── gates.tsx                           # /gates — 🛡️ Adaptive Gate Policies & Permission Broker Portal
    ├── finops.tsx                          # /finops — 📊 FinOps (Setup + Run vs TTM, breakdown by LLM Tier/Effort) & Cognitive Governance (SM-C1..C3, SM-A1..A3)
    ├── wizards/
    │   └── $wizardType.tsx                 # /wizards/$wizardType — 🪄 DBOS Durable Initialization Wizards (sdlc-tech-lead | ops-manager | secops-admin)
    └── settings.tsx                        # /settings — Settings Hub Layout (Guard: at least read on 1 settings sub-domain)
        ├── iam.tsx                         # /settings/iam — 6-verb RBAC/ABAC Matrix (create, read, update, delete, execute, grant), OIDC IdP, Service Principals, Delegations
        ├── connectors.tsx                  # /settings/connectors — Connector instances per scope, write-only SecretField, DBOS Test-Connection, C0-C3 Classification & PII
        ├── ai-models.tsx                   # /settings/ai-models — Abstract mapping Tiers (simple €/medium €€/complex €€€/auto) & Effort -> LiteLLM Providers, Hierarchical Quotas
        ├── packs.tsx                       # /settings/packs — Installed Packs Registry (entry_points) vs enabled per scope, JSON Schema config, Drain/Force
        ├── workflows.tsx                   # /settings/workflows — Versioned execution policies (retries, timeouts, circuit-breakers) & global Studio governance
        └── audit.tsx                       # /settings/audit — Config change ledger (SettingsChanged), Outbox/DLQ Console & bounded Replay (--dry-run)
```

### 2.2 Structural ASCII Wireframes of Key Surfaces

#### A. Bimodal Hybrid `/login` Screen (EXEMPLE Screen 1)
```text
+--------------------------------------------------------------------------------------------------+
|  [ORCIA Logo]  ORCIA — Human-Led, Agent-Accelerated Orchestration            [🌐 FR/EN] [🌙 Theme] |
+--------------------------------------------------------------------------------------------------+
|                                                                                                  |
|                        +------------------------------------------------+                        |
|                        |            Sign in to your workspace           |                        |
|                        |   AI Multi-Agent Governance & Orchestration    |                        |
|                        |                                                |                        |
|                        |  [ 🔐 Sign in with Enterprise SSO ]            |  <-- Primary OIDC CTA  |
|                        |       (Keycloak / Entra ID / Okta — PKCE)      |                        |
|                        |                                                |                        |
|                        |  ────────────── or local access ────────────── |                        |
|                        |  ▸ Local sign-in / Break-glass Administrator   |  <-- Collapsed accord. |
|                        |    Email: [ admin@orcia.local              ]   |                        |
|                        |    Password: [ •••••••••••••••• ] [👁️]         |                        |
|                        |    2FA TOTP Code: [ 123 456 ]                  |                        |
|                        |    [ Sign in locally ]                         |                        |
|                        |                                                |                        |
|                        |  🛡️ Session protected by HttpOnly cookie       |                        |
|                        +------------------------------------------------+                        |
+--------------------------------------------------------------------------------------------------+
```

#### B. Enriched Direction C Global Shell & Anti-Empty-State Home (EXEMPLE Screens 2 & 20)
```text
+--------------------------------------------------------------------------------------------------+
| [ORCIA] | 🗂️ Scope (⌘W): [BU Payments ▾] > [WS Core-Ledger (BUILD) ▾]      | 🏃 Sprint 42 (D-4)  |
|         | 🟢 DBOS PG18  🟢 Outbox (0 DLQ)  [PROD]      [🔍 ⌘K] [💬 AI] [🔔 3] [🌐 EN] [🟢 Marc ▾]|
+---------+----------------------------------------------------------------------------------------+
| [« Rail]|  Hello, Marc! 👋                                    [🪄 Launch a Bootstrap Wizard]     |
|         |  +----------------------------------------------+  +----------------------------------+ |
| 💬 Cock.|  | 🏃 ACTIVE SPRINT CONTEXT: Sprint 42 (BUILD)  |  | 📊 BATCH HEALTH & GOVERNANCE     | |
| 🔔 Inbox|  | 14 US (8 Done, 4 In Progress, 2 Blocked)     |  | • 2 Runs awaiting Anchor ✍️      | |
| 📦 Cat. |  | Source: jira://PAY-SPRINT-42 • git://main    |  | • 1 AI Arbitration paused ⚖️     | |
| 🧬 Onto.|  | [⚡ Audit sprint risks with AI]              |  | • FinOps Budget: $42.10 / $200   | |
| 🛡️ Gates|  +----------------------------------------------+  +----------------------------------+ |
| 📊 FinOp|                                                                                        |
| ⚙️ Sett.|  +----------------------------------------------------------------------------------+  |
| ─────── |  | 💬 What would you like to orchestrate or analyze today?                           |  |
| 📦 Pack |  | [ e.g., Verify FX PRD compliance against partner API v3...                      ] |  |
|  SDLC   |  | 🔌 RAG Sources: [ All authorized sources (4) ▾ ]        [🧠 Tier: Auto ▾]   [➤]   |  |
|  v1.2   |  +----------------------------------------------------------------------------------+  |
+---------+----------------------------------------------------------------------------------------+
```

#### C. Visual Workflow Studio: Top Governance Bar & `COUCHES · N` Inspector (EXEMPLE Screens 5 to 19)
```text
+--------------------------------------------------------------------------------------------------+
| ← Workflow Studio / Technical Design & Validation (v1.2.0-draft)       [Badge: EDITABLE DRAFT]   |
| [📚 Library] [🧠 AI Pre-prompt] [📜 Contract ({p1}..{p5})] [⚡ Triggers] [▷ Test] [Publish]       |
+--------------------------------------------------------------------------------------------------+
|                           @xyflow/react CANVAS (Direction C Grid)                                |
|                                                                                                  |
|   +-----------------------------------+              +---------------------------------------+   |
|   | [1] Scoping & Business Intent     |              | [2] Architecture & Security Analysis    |   |
|   | ✍️ Mandatory Human Anchor         | ──[🛡️ Gate]─►| 🤖 Executor Agent • [COUCHES · 9 ▾]     |   |
|   | 🧠 Tier: Medium (€€) • Balanced   |   Determ.+   | 🧠 Tier: Complex (€€€) • Deep          |   |
|   | 🔌 git:// (Read) • jira:// (Read) |    Human     | 🔌 confluence:// (Read) • jira://(Wrt) |   |
|   +-----------------------------------+              +---------------------------------------+   |
|                                                                  │                               |
|                                       +--------------------------▼---------------------------+   |
|                                       | LAYERS INSPECTOR (SUB_WORKFLOW: 9 layers)            |   |
|                                       | ── 1. Inputs & Context ───────────────────────────── |   |
|                                       |  ⠿ [1] PRD & KB Chunks Collection        [👁️] [🗑️]  |   |
|                                       |  ⠿ [2] Ontology N1..N3 Resolution        [👁️] [🗑️]  |   |
|                                       | ── 2. Capabilities & Reasoning ───────────────────── |   |
|                                       |  ⠿ [3] OpenAPI API Impact Analysis       [👁️] [🗑️]  |   |
|                                       |  ⠿ [4] CVE & Dependency Scan (SKIPPED)   [🚫] [🗑️]  |   |
|                                       | ── 3. Deliverables & Pre-Gates ───────────────────── |   |
|                                       |  ⠿ [9] 4-Block Briefing Synthesis        [👁️] [🗑️]  |   |
|                                       | [+ Add a layer]                                      |   |
|                                       +------------------------------------------------------+   |
+--------------------------------------------------------------------------------------------------+
```

---

## 3. New `@orcia/ui` Design System Components & Primitives (`packages/ui`)

In compliance with `@orcia/ui` isolation rules (zero router or HTTP client imports, styling solely via Direction C `tokens.css`, `i18n` FR/EN injected via props, maximum 2 typefaces `Inter`/`Geist Sans` + `JetBrains Mono`), the following components are standardized:

| `@orcia/ui` Component                                 | Sub-package                   | Responsibility & UX/UI Invariants                                                                                                                                                                                                                                                               |
| :---------------------------------------------------- | :---------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **`<PermissionGuard />`**                             | `packages/ui/src/primitives/` | Declarative wrapper accepting `verb: "create" \| "read" \| "update" \| "delete" \| "execute" \| "grant"`, `fallbackMode: "passive-lock" \| "disabled" \| "hidden"`. In `"passive-lock"` mode (default), displays the `🔒 Not authorized` badge and triggers the access request modal (`AccessRequested` Outbox) without ever exposing the underlying secret. |
| **`<SecretField />`**                                 | `packages/ui/src/primitives/` | Write-only input field backed by the `SecretInput` (`keep \| set \| clear`) and `SecretStatus` (`configured`, `fingerprint: "sha256:8-hex"`, `updated_at`) contract. **Never** pre-fills the value or a fake mask submitted by mistake; displays the monospace fingerprint and explicit *Replace secret* / *Clear* buttons. |
| **`<CollapsibleAppRail />`**                          | `packages/ui/src/shell/`      | Evolution of `GlobalSidebar` supporting **Rail Mode (`68px`, shortcut `[`)** persisted per user, displaying the **active Business Pack** badge (`orcia-pack-sdlc`) in the footer and real-time pills (amber required-actions counter, Outbox health dot). |
| **`<GuidanceDrawer />`**                              | `packages/ui/src/shell/`      | Collapsible methodological side panel in **5 numbered steps** (*1. What this screen is for, 2. Prerequisites, 3. Recommended steps, 4. Security guardrails, 5. Verification*) accompanying configuration screens (Sources, Connectors, Studio, IAM). |
| **`<ScopedPromptBox />` & `<SprintContextWidget />`** | `packages/ui/src/cockpit/`    | Anti-Empty-State home building blocks: prompt area with explicit RAG document scope selector + quick LLM Tier selector, and active Sprint/Batch card with 1-click AI audit button. |
| **`<ProductLifecycleCard />`**                        | `packages/ui/src/workspaces/` | Space/product card displaying the semantic phase badge **`RUN`** (emerald), **`BUILD`** (cobalt), or **`MIGRATION`** (amber), attached sources, and recommended workflows. |
| **`<WorkflowTopGovernanceBar />`**                    | `packages/ui/src/studio/`     | Studio top toolbar grouping `Library`, `AI Pre-prompt` (with `sha256` badge), `Workflow Contract` (`{pi}` + expected sections), `Triggers`, `▷ Test` (*What-If* dry-run), and `Publish` (immutable `vX.Y.Z-draft` fork). |
| **`<LayersInspectorPopover />`**                      | `packages/ui/src/studio/`     | `COUCHES · N` popover on composite nodes (`SUB_WORKFLOW`), organizing sub-steps into 3 zones (*Inputs*, *Capabilities*, *Deliverables*) with visibility switch `👁️` (`enabled: false -> SKIPPED`), deletion, and reordering. |
| **`<InferenceTierBadge />` & `<EffortSelector />`**   | `packages/ui/src/primitives/` | Standardized selectors and badges for cognitive tiers (`Simple €`, `Medium €€`, `Complex €€€`, `Auto ⚡`) and effort levels (`Default`, `Fast`, `Balanced`, `Deep`). |

---

## 4. Multi-Epic Adjustment Strategy (Epics 5, 6, 7 & Epic 8)

Rather than reopening **Epics 1 to 4**, which are already completed and validated (`done`), the evolutions from the EXEMPLE analysis and the Config Hub audit are cleanly distributed across **Epics 5, 6, and 7** (still in `backlog`) and the new **Epic 8**:

### 4.1 Adjustments in Epic 5 (Notifications, Multi-Run Supervision, `/workspaces` & Global Shell)
- **`Story 5.2` (enriched)**:
  - Integrates into `/workspaces` the qualification of Workspaces/Products by lifecycle phase (**`RUN | BUILD | MIGRATION`** via `<ProductLifecycleCard />`, EXEMPLE Screen 20) and the 5-step methodological **`<GuidanceDrawer />`** panel on the *2. Dedicated & Shared Sources* tab (EXEMPLE Screens 3–4).
- **New `Story 5.4`: Enriched Direction C Global Shell (Bimodal `/login` Screen, Collapsible Rail Mode, DBOS/Outbox Health Header & Scoped Anti-Empty-State Home)**:
  - Delivers the dedicated **`/login`** route (primary OIDC SSO + collapsed local Argon2id/TOTP admin accordion, typed RFC 9457 error states, EXEMPLE Screen 1).
  - Delivers **Rail Mode (`68px`, `<CollapsibleAppRail />`)** for the left Sidebar with active Pack badge, as well as real-time system health indicators in the Top Bar (`DBOS/PG18`, `Outbox DLQ`, `PROD/STAGING` environment).
  - Delivers the **Anti-Empty-State home page (`/`)** combining **`<SprintContextWidget />`** (with 1-click *"Audit sprint / batch risks"* CTA) and **`<ScopedPromptBox />`** (explicit RAG source selector filtered by the Permission Broker, EXEMPLE Screen 2).

### 4.2 Adjustments in Epic 6 (Immutable Audit, FinOps & Executive Governance)
- **`Story 6.1` (enriched)**:
  - The `audit_ledger` subscriber also consumes the transactional **`SettingsChanged`** event (before/after hash, modified keys, zero secret values) and archives the `SHA-256` fingerprint of the **AI Pre-prompt** and **Workflow Contract** in each Run's provenance.
- **`Story 6.2` (enriched)**:
  - The FinOps engine enforces **hierarchical budget ceilings (`GLOBAL -> BU -> TEAM -> WORKSPACE`)** on every costly LLM call and breaks down costs by **`InferenceTier` (`simple | medium | complex | auto`)**, **Effort level (`default | fast | balanced | deep`)**, and `auto` router escalation (`inference_attempts`).

### 4.3 Adjustments in Epic 7 (Autonomous Execution, Triggers & Auto-Remediation)
- **`Story 7.1` (enriched)**:
  - Autonomy Contract `service_principal` identities rely on the **`execute`** verb of the 6-verb model (`Story 8.1`) and enforce **per-step connector least privilege (`Read` vs `Write`)** defined in the Studio (`Story 8.5`).
- **`Story 7.2` (enriched)**:
  - The **`⚡ Triggers`** button in the Studio top bar (`Story 8.5`) directly configures the `workflow_triggers` entries (`CRON` via `@DBOS.scheduled`, `WEBHOOK`, `LOG_SINK_ALERT`, and `domain_events_outbox` listeners) managed by `Story 7.2`.

### 4.4 Final Structuring of Epic 8 (`Stories 8.1` to `8.6`)

**Epic 8** seamlessly merges the 6 stories from `epic-8-settings-hub-study.md`, the `AD-21` architecture requirements from `config-hub-spec-readiness-audit-2026-10-28.md` (`EPIC-08-CONFIG-HUB`), and the 20 screens from `rework-from-exemple-2026-10-30.md`:

| Story           | Title & Scope                                                                                                                                                                     | EXEMPLE & Config Hub Audit Coverage (`AD-21`)                                                                                                                                                                                          |
| :-------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **`Story 8.1`** | **6-Verb Hierarchical RBAC/ABAC Authorization Model (`create, read, update, delete, execute, grant`), Bounded Delegation & Anti-Lockout Invariants**                              | `Org -> BU -> Team -> Workspace -> Pack -> Resource -> Action` tree; delegation confinement (`grant`); passive discovery (`🔒 Not authorized` + `AccessRequested`); preparatory columns `ACTION_ITEM-8.1..8.3`; anti-lockout invariants (`ERR_ADMIN_LOCKOUT_PREVENTED`). |
| **`Story 8.2`** | **LLM Cognitive Abstraction (`simple, medium, complex, auto`), Effort Levels (`default, fast, balanced, deep`), Hierarchical Budgets & DBOS Deterministic Escalation**              | `/settings/ai-models` screen; per-Workspace mapping; `auto` router escalating on Deterministic Gate failure traced in `inference_attempts`; `409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS` guard (Drain/Force); subject to `PROC-01`.            |
| **`Story 8.3`** | **Versioned Settings Foundation (`platform_settings`, `ETag`/`If-Match` `412`), Write-Only Secret Contract (`SecretInput`/`SecretStatus`), `/settings/*` Shell & `<PermissionGuard>` / `<SecretField>` Primitives** | `platform_settings` table; `SettingsChanged` event; 6 sub-routes `/settings/{iam,connectors,ai-models,packs,workflows,audit}`; canary secret test (`0` leaks); `/settings/audit` console with bounded Outbox replay (`dry_run: true`). <!-- pragma: allowlist secret --> |
| **`Story 8.4`** | **Connectors Hub (`/settings/connectors`), DBOS Fail-Fast Connection Test, Ingestion Guardrails (`C0–C3` Classification, PII Arbitration, `0 char` OCR Linter) & RAG Reciprocity Test** | EXEMPLE Screens 3 & 4: `workspace_datasources` instances CRUD; `SecretField`; `C0-C2` vs `C3` classification; PII detection + arbitration modal (`Pseudonymize` / `Index` / `Cancel`); empty scanned PDF rejection; *"Verify it responds"* button with mandatory citation. |
| **`Story 8.5`** | **Enriched Visual Workflow Studio (5 Lifecycle Tabs, `Pre-prompt`/`Contract`/`Triggers`/`Test` Governance Bar, `COUCHES · N` Inspector, Connector Least Privilege) & Packs Registry (`/settings/packs`)** | EXEMPLE Screens 5 to 19: 5 Studio tabs; immutable fork `vX.Y.Z-draft`; typed `{pi}` Contract + Gate-verified Markdown sections; `COUCHES · N` inspector (`enabled: false -> SKIPPED`); per-step `Read` vs `Write` connector token; per-scope Pack activation + JSON Schema. |
| **`Story 8.6`** | **Role-Guided Initialization Journeys (3 DBOS Durable Wizards `wizard_sessions`), Pre-Filled Demo Space (*Zero Empty-State*) & End-to-End Validation**                            | 3 Wizards tailored to Human Role (*SDLC Tech Lead*, *Business/Ops Manager*, *Platform/SecOps Admin*) persisted in `wizard_sessions`; fail-fast test button at every step; pre-wired Demo Workspace.                                     |

---

## 5. Recommended Execution Sequence

```mermaid
flowchart LR
    subgraph E5["Epic 5 — Notifications, /workspaces & Global Shell"]
        S51["Story 5.1: Inbox & SSE Claim < 500ms\n+ ResourceLeasePort (DEC-CONC-01)"]
        S52["Story 5.2: Multi-Run Supervision, ⌘W,\n/workspaces 4 tabs + RUN/BUILD/MIGRATION"]
        S53["Story 5.3: 3-Breakpoint Responsive,\nMobile Companion & WCAG 2.2 AA"]
        S54["Story 5.4: Bimodal /login Screen, Rail Mode,\nHealth Header & Anti-Empty-State Home"]
        S51 --> S52 --> S53 --> S54
    end

    subgraph E8["Epic 8 — Settings Hub, 6-Verb RBAC, Cognitive Routing & Advanced Studio"]
        S81["Story 8.1: 6-Verb RBAC/ABAC\n(create..grant) & Anti-Lockout"]
        S82["Story 8.2: LLM Tiers (simple..auto),\nEffort & DBOS Escalation"]
        S83["Story 8.3: platform_settings (ETag 412),\nSecretField, /settings/* & Outbox Replay"]
        S84["Story 8.4: Connectors Hub, C0-C3/PII Gates,\nOCR Linter & RAG Reciprocity Test"]
        S85["Story 8.5: Advanced Studio (5 Tabs, Contract,\nPre-prompt, COUCHES · N) & /settings/packs"]
        S86["Story 8.6: 3 DBOS Durable Wizards\n& Zero Empty-State Demo Workspace"]
        S81 --> S83
        S82 --> S83
        S83 --> S84 --> S85 --> S86
    end

    subgraph E6["Epic 6 — Immutable Audit, FinOps & Governance"]
        S61["Story 6.1: Append-Only audit_ledger\n+ SettingsChanged & Export"]
        S62["Story 6.2: Setup+Run FinOps, Hierarchical\nQuotas & Tier/Effort Breakdown"]
        S63["Story 6.3: Cognitive Impact (SM-C1..C3)\n& Anti-Rubber-Stamping"]
        S61 --> S62 --> S63
    end

    subgraph E7["Epic 7 — Autonomous Execution, Triggers & Auto-Remediation"]
        S71["Story 7.1: Autonomy Contract\n& Scoped SP (execute verb)"]
        S72["Story 7.2: Idempotent Triggers\n(Webhook, Log-Sink, Cron) & Studio"]
        S73["Story 7.3: Tier-2 Sandbox TDD\nAuto-Remediation Loop & Rollback"]
        S74["Story 7.4: AutonomousExecutionBadge,\nKill-Switch & Metrics SM-A1..A3"]
        S71 --> S72 --> S73 --> S74
    end

    E5 --> E8 --> E6 --> E7
```

> [!TIP]
> **Why execute Epic 8 right after Epic 5 (or its foundational building blocks `8.1`–`8.3` before Epics 6 and 7)?**
> - **Epic 6 (`6.1`, `6.2`)** directly benefits from `SettingsChanged` events (`8.3`), hierarchical budgets, and the `inference_attempts` table for LLM Tiers/Effort (`8.2`).
> - **Epic 7 (`7.1`, `7.2`)** directly reuses the `execute` verb and `Service Principals` lifecycle (`8.1`/`8.3`) as well as the Studio's `⚡ Triggers` modal (`8.5`).
