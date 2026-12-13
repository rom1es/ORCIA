# 2026-11-06 — Multi-Team Attachment, Team-Billed Private Workspaces, Strict AI Call Locking Chain & 3-Group Context Switcher

> **File Naming Convention (Mandatory — created BEFORE any code change)**:
> - Adjustment, fix, or out-of-story evolution request: `docs/implementation-artifacts/tech-lead-reports/2026-11-06-rattachement-equipe-facturation-espaces-prives-et-selecteur-contexte-tech-lead-report.md`

- **Date**: 2026-11-06
- **Story / Sprint Key**: `2026-11-06-rattachement-equipe-facturation-espaces-prives-et-selecteur-contexte` (`Post-Epic 12 / FinOps Governance, Domain Model & Context Switcher`)
- **Author / Context**: Winston (System Architect) & Sally (UX/UI Designer) — Implementation of the user-validated synthesis: (1) 2-step Day-0 First Administrator onboarding flow (Option 1) with multi-team attachment (`memberTeamIds`), (2) Multi-Team per User and Multi-Workspace per Team relational model with Private Workspaces (`PRIVATE_USER`), Collective (`STANDARD`), and Confidential (`CONFIDENTIAL_RESTRICTED`) systematically attached to a Team for FinOps billing (`ownerOrgUnitId` — Option 2), (3) Strict locking chain "Zero LLM calls without Billing Team + Workspace + AI Model" with circled red `!` indicator and red tooltip (`DisabledButtonAlertIndicator`), (4) Redesign of the top-bar context switcher (`TopHeaderBar`) into 3 explicit groups (`🔒 My Private Spaces`, `👥 My Teams & Spaces`, `🏢 Organization Supervision`) and contextual filtering across screens, and (5) Enrichment of the architecture FAQ (`architecture.md`, `faq-architecture-modele-metier.md`).
- **Associated Commits**: branch `feat/team-billing-private-workspaces-and-scope-switcher`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Business & FinOps governance problem**:
  1. **Multi-Team Attachment & Day-0 First Administrator Flow (2-step Option 1)**:
     - On first boot (Day 0), the `first-boot-admin-setup-modal` creates only the technical identity of the Platform Administrator (`Full name`, `Email address`, `Password`) with `memberTeamIds: []` (`0` attached teams).
     - Consequently, even the Platform Administrator cannot make any billable LLM call until at least one **Team (`TEAM`)** has been created in `⚙️ Settings > Organization & Permissions` and their account is attached to it (checkbox "Attach my account to this team (billing & access)" checked by default when creating a Team, plus a 1-click button on each existing Team to attach/detach). A user can belong to **multiple Teams simultaneously** (`memberTeamIds`).
  2. **Private Workspaces (`PRIVATE_USER`) vs. Collective (`STANDARD`) vs. Confidential (`CONFIDENTIAL_RESTRICTED`) — FinOps Option 2**:
     - A user may need a personal/private workspace (`PRIVATE_USER`: drafts, explorations, private folders) visible only to them, in addition to their teams' collective spaces (`STANDARD`) and isolated confidential spaces (`CONFIDENTIAL_RESTRICTED`).
     - However, **no workspace can exist "unanchored" without budget allocation**: every `Workspace` (including `PRIVATE_USER`) must obligatorily be attached to a **Billing Team (`ownerOrgUnitId` / `ownerOrgUnitName`)** so that every consumed LLM token is charged to an identified team.
  3. **Strict Locking Chain "Zero LLM Calls without Billing Team + Workspace + AI Model"**:
     - Until all 3 links (`Billing Team` + `Workspace` + `AI Model`) are in place, all entry points triggering an LLM call and workspace submission without a team/name display the `DisabledButtonAlertIndicator` visual lock (disabled button + right-aligned circled red `!` badge + red-text tooltip) and an explicit notification in `🔔 Notifications`.
  4. **3-Group Context Switcher (`TopHeaderBar`) & Contextual Filtering**:
     - The `topbar-workspace-dropdown-menu` dropdown must clearly organize scopes into **3 explicit groups**:
       - `🔒 My Private Spaces` (`PRIVATE_USER` spaces showing the billing team `Space Name · Team X`),
       - `👥 My Teams & Spaces` (the `TEAM` units the user belongs to and their `STANDARD` / `CONFIDENTIAL_RESTRICTED` Spaces),
       - `🏢 Organization Supervision` (`ORCIA Global Platform` and `BU` Business Units).
     - Selecting an item in this menu updates `activeScopeId` and immediately adapts the context in `CockpitFeaturePanel`, `WorkspacesFeaturePanel`, `GatesFeaturePanel`, and `/activity`.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `gitnexus_impact({target: "usePlatformSetup", direction: "upstream", repo: "/home/romain/Documents/Projects/ORCIA"})`: `impactedCount: 34` (`risk: HIGH`, `11` direct callers at `d=1`: `InnerShellContainer`, `WorkspacesFeaturePanel`, `CockpitFeaturePanel`, `GatesFeaturePanel`, `FinopsFeaturePanel`, `InboxFeaturePanel`, `CatalogFeaturePanel`, `OntologyFeaturePanel`, `ActivityLogRouteView`, `SettingsHubView`).
  - `gitnexus_impact({target: "WorkspacesFeaturePanel", direction: "upstream", repo: "/home/romain/Documents/Projects/ORCIA"})`: `impactedCount: 16` (`risk: LOW`, mounted via `ModuleWorkspaceView` on `/workspaces` and `/spaces`).
  - `gitnexus_context({name: "FourZoneDirectionCShell", repo: "/home/romain/Documents/Projects/ORCIA"})`: called by `InnerShellContainer` (`apps/web/src/components/ShellContainer.tsx`).
- **File-size control (`<= 300–400 lines`) & Modular splitting**:
  - `apps/web/src/features/workspaces/index.tsx` is currently `481` lines $\rightarrow$ **Mandatory split** by extracting the space creation panel and contextual filter banner into a dedicated subcomponent `apps/web/src/features/workspaces/CreateWorkspaceCard.tsx` to bring `features/workspaces/index.tsx` under `380` lines.
  - `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` is `299` lines $\rightarrow$ keep under `360` lines while adding multi-team attachment (`memberTeamIds`, checkbox "Attach my account to this team (billing & access)", and 1-click `Attach my account` / `Remove my attachment` button).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No destructive SQL migration required: the `workspaces` table already has `owner_org_unit_id UUID NOT NULL REFERENCES org_units(id) ON DELETE RESTRICT` and `visibility_mode`, and `platform_setup_snapshot` already persists all enriched properties in JSONB (`memberTeamIds`, `ownerOrgUnitId`, `ownerOrgUnitName`, `ownerUserId`, `visibilityMode: "STANDARD" | "CONFIDENTIAL_RESTRICTED" | "PRIVATE_USER"`).
- Documentation in `architecture.md` and `faq-architecture-modele-metier.md` of the `visibility_mode IN ('STANDARD', 'CONFIDENTIAL_RESTRICTED', 'PRIVATE_USER')` evolution and multi-team relation.

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- Unchanged on the Python side (all `lint-imports` and `ruff` contracts remain 100% green).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Transparent persistence via `GET/PUT /api/v1/bootstrap/platform-setup-state` (`@orcia/api-client`) already wired in `platformSetupStore.tsx`.

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
1. **`packages/ui` (`@orcia/ui`)**:
   - Extend `WorkspaceVisibilityMode = "STANDARD" | "CONFIDENTIAL_RESTRICTED" | "PRIVATE_USER"` in `WorkspaceControlCenter.tsx`, `ProductLifecycleCard.tsx`, `WorkspaceTopologyPanel.tsx`, and `shell/types.ts`.
   - Enrich `ControlCenterWorkspaceGovItem` with `ownerOrgUnitId?: string`, `ownerOrgUnitName?: string`, and `ownerUserId?: string`.
   - In `WorkspaceTopologyPanel.tsx` and `ProductLifecycleCard.tsx`, clearly display the visibility badge (`PRIVATE_USER` $\rightarrow$ `🔒 Private (Billed to team)`, `CONFIDENTIAL_RESTRICTED` $\rightarrow$ `Confidential`, `STANDARD` $\rightarrow$ `Team collective`) and the Billing Team name (`ownerOrgUnitName`).
2. **`apps/web/src/components/platformSetupStore.tsx`**:
   - Enrich `ConfiguredPlatformAdmin` with `readonly memberTeamIds?: readonly string[]` (initialized to `[]` in `createPlatformAdmin` — Day-0 Step A).
   - Add `toggleAdminTeamMembership(teamId: string)` in `PlatformSetupContextValue` allowing the administrator account to be attached to or detached from a Team (`TEAM`) with an audit trail in the Activity Log.
   - In `addOrgUnit`, accept an `attachCurrentAdmin?: boolean` option (defaulting to `true` when `level === "TEAM"`) to automatically attach the account to the newly created Team, and remove the team from `memberTeamIds` during `removeOrgUnit`, while preventing deletion of a Team or BU to which a Workspace (`workspaces.some(w => w.ownerOrgUnitId === orgUnitId)`) is attached (`ON DELETE RESTRICT`).
   - In `createWorkspace`, accept `visibilityMode: "STANDARD" | "CONFIDENTIAL_RESTRICTED" | "PRIVATE_USER"` and `ownerOrgUnitId?: string` (resolved to the selected team, or the first available `TEAM`, or the first available unit for backward compatibility with existing tests).
3. **`apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` & `SettingsIamOrganizationSection.tsx`**:
   - When `orgLevel === "TEAM"`, display the `org-unit-attach-admin-checkbox` checkbox (checked by default) *"Attach my account to this team (billing & AI access)"*.
   - On each Team row (`u.level === "TEAM"`), display the `org-unit-member-badge-${u.id}` badge (`✓ Member · AI billing active` or `Not attached`) and the 1-click button `toggle-team-membership-btn-${u.id}` (`Remove my attachment` / `+ Attach my account`).
4. **`apps/web/src/features/workspaces/CreateWorkspaceCard.tsx` & `apps/web/src/features/workspaces/index.tsx`**:
   - Create `CreateWorkspaceCard.tsx` with:
     - FinOps attachment/billing Team selector (`data-testid="workspace-owner-team-select"`),
     - Enriched visibility selector (`STANDARD`, `PRIVATE_USER`, `CONFIDENTIAL_RESTRICTED`),
     - `create-workspace-submit-btn` button equipped with `DisabledButtonAlertIndicator` (disabled with red `!` and red tooltip while the space name is empty).
   - Dynamically filter and pre-select displayed spaces in `WorkspacesFeaturePanel` according to the active context (`activeScopeId`) selected in `TopHeaderBar`, with a `workspace-active-scope-banner` contextual banner.
5. **`apps/web/src/components/ShellContainer.tsx`**:
   - Organize `workspaceOptions` into **3 explicit groups**:
     - `🔒 My Private Spaces` (`PRIVATE_USER`, label `${ws.name} · ${ws.ownerOrgUnitName}`),
     - `👥 My Teams & Spaces` (`TEAM` Teams and `STANDARD` / `CONFIDENTIAL_RESTRICTED` Spaces),
     - `🏢 Organization Supervision` (`ORCIA Global Platform` and `BU` Business Units).
   - Enrich lock reasons (`disabledMenuKeys`) and Notification Center (`🔔 Notifications`) cards to explicitly state the **"Billing Team + Workspace + AI Model"** chain (including a dedicated `setup-billing-team-missing` notification until a billing Team is attached).
   - Contextually filter `CockpitFeaturePanel` by `activeScopeId`.
6. **FAQ Documentation (`architecture.md` & `faq-architecture-modele-metier.md`)**:
   - Add `Q2` (Multi-Team per User, Multi-Workspace per Team, and Team-attached Private Spaces `PRIVATE_USER` for FinOps billing — Option 2), `Q3` (Strict locking chain "Zero LLM calls without Billing Team + Workspace + AI Model" and 2-step Day-0 onboarding flow — Option 1), and `Q4` (3-group top-bar context switcher).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed & Modified Files

| File | Action | Role & Changes Implemented |
| :--- | :--- | :--- |
| `packages/ui/src/shell/types.ts` & `packages/ui/src/index.ts` | Modified | Added and exported `WorkspaceVisibilityMode = "STANDARD" \| "CONFIDENTIAL_RESTRICTED" \| "PRIVATE_USER"` on `UiWorkspaceCardView`. |
| `packages/ui/src/primitives/ProductLifecycleCard.tsx` | Modified | Added support for `"PRIVATE_USER"` mode (*🔒 Private (Billed to team)*) and optional display of the Billing Team name (`ownerOrgUnitName`). |
| `packages/ui/src/primitives/WorkspaceControlCenter.tsx` | Modified | Enriched `ControlCenterWorkspaceGovItem` with `"PRIVATE_USER"`, `ownerOrgUnitId`, `ownerOrgUnitName`, `ownerUserId`, and passed them down to `ProductLifecycleCard`. |
| `packages/ui/src/shell/WorkspaceTopologyPanel.tsx` | Modified | Added `"cobalt"` badge for `"PRIVATE_USER"` visibility mode. |
| `apps/web/src/components/platformSetupStore.tsx` | Modified | Added `memberTeamIds` (`[]` on Day 0 — Step A) on `ConfiguredPlatformAdmin`, `toggleAdminTeamMembership(teamId)` method, `attachCurrentAdmin` option (default `true` for `TEAM`) in `addOrgUnit`, anti-orphan guard on `removeOrgUnit` when a `Workspace` is attached to the unit, and support for `PRIVATE_USER` + `ownerOrgUnitId` / `ownerOrgUnitName` / `ownerUserId` in `createWorkspace`. |
| `apps/web/src/routes/settings.tsx`, `SettingsIamOrganizationSection.tsx` & `SettingsOrganizationUnitsBlock.tsx` | Modified | Day-0 Step B flow: `admin-team-membership-summary-badge` summary badge, `org-unit-attach-admin-checkbox` when creating a Team (`TEAM`), `org-unit-member-badge-${u.id}` badge, and 1-click `toggle-team-membership-btn-${u.id}` button for multi-team attachment. |
| `apps/web/src/features/workspaces/CreateWorkspaceCard.tsx` | **Created (`266` lines)** | Modular extraction of the Workspace creation form and contextual filter banner (`workspace-active-scope-banner`), billing Team selector (`workspace-owner-team-select`), 3 visibility modes (`STANDARD`, `PRIVATE_USER`, `CONFIDENTIAL_RESTRICTED`), and `DisabledButtonAlertIndicator` on `create-workspace-submit-btn`. |
| `apps/web/src/features/workspaces/index.tsx` | Modified (`370` lines, reduced from `481` lines) | Used `CreateWorkspaceCard`, dynamically filtered spaces by `activeScopeId` (Space, Team, BU, or Global Platform), and passed `ownerOrgUnitId`/`ownerOrgUnitName` to `WorkspaceControlCenter`. |
| `apps/web/src/components/ShellContainer.tsx` | Modified | Structured `workspaceOptions` into **3 explicit groups** (`🔒 My Private Spaces`, `👥 My Teams & Spaces`, `🏢 Organization Supervision`), FinOps locking chain (`disabledMenuKeys`), and dedicated `setup-billing-team-missing` notification. |
| `apps/web/src/features/cockpit/index.tsx`, `apps/web/src/features/gates/index.tsx` & `apps/web/src/routes/activity.tsx` | Modified | Dynamic contextual filtering on `activeScopeId` (`cockpit-active-scope-badge`, `gates-active-scope-badge`, inclusion of `childWorkspaces` attached to each `TEAM`/`BU` in `/activity`). |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/faq-architecture-modele-metier.md` & `architecture.md` | Modified | Enriched the architecture FAQ (Winston) with `Q2` (Multi-Team, Multi-Workspace & Private Spaces `PRIVATE_USER` FinOps Option 2), `Q3` (2-step Day-0 flow Option 1 & LLM locking chain), and `Q4` (3-group `TopHeaderBar` context switcher). |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modified | Added end-to-end integration test covering the 2-step Day-0 flow, multi-team attachment, team-billed Private Space creation, owner-team deletion protection, and 3-group context switcher. |

### 3.2 Quantitative Metrics & Validation of the 5 Layers (`AD-17`) and 5 Guardrails
- **`pnpm turbo run lint typecheck test`**: **9/9 tasks passed** (`@orcia/ui`: `65` tests passed; `@orcia/web`: `36` tests passed across 4 test files, including `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `design-system-look-and-feel-isolation.test.tsx`, `orcia-showcase-site.test.tsx`, and `i18n-and-shell.test.tsx`).
- **Python Quality & Architecture**:
  - `.venv/bin/ruff check .`: `All checks passed!`
  - `.venv/bin/lint-imports`: `5 contracts kept, 0 broken.`
  - `lint_spine.py`: `0 findings.`
- **File-Size Control (`<= 400 lines`)**: `features/workspaces/index.tsx` reduced from `481` to `370` lines by extracting `CreateWorkspaceCard.tsx` (`266` lines).
- **Showcase Site Sync (`/showcase` & `docs/site-catalog/index.html`)**: `pnpm site:sync && pnpm site:check` executed successfully (`39` Tech Lead reports synced).
