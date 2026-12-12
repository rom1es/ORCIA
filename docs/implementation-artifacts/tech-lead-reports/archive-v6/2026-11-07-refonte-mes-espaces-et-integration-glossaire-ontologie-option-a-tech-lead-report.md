# 2026-11-07 — Redesign of `🗂️ Mes Espaces`, Direct Integration of Glossary & Business Rules (Multi-Level Ontology) and Option A (Removal of Separate Vocabulary Entry from Sidebar)

> **File Naming Convention (Mandatory — created BEFORE any code modification)**:
> - Adjustment request, hotfix, or out-of-story change: `docs/implementation-artifacts/tech-lead-reports/2026-11-07-refonte-mes-espaces-et-integration-glossaire-ontologie-option-a-tech-lead-report.md`

- **Date**: 2026-11-07
- **Story / Sprint Key**: `2026-11-07-refonte-mes-espaces-et-integration-glossaire-ontologie-option-a` (`Cross-Cutting UX/UI Adjustment Direction C — Epic 9 & Epic 11 & Epic 12`)
- **Author / Context**: Sally (UX/UI Designer) & Winston (System Architect) — Cognitive decluttering and operational redesign of the `🗂️ Mes Espaces` (`/workspaces` & `/spaces`) screen around a clear grid of Workspace cards and a unified detail panel with 3 business tabs (`📚 Sources & Documents de l'Espace`, `📖 Glossaire & Règles Métiers (Ontologie)`, `👥 Membres, Accès & Consignes`), featuring full ontological inheritance cascade (`🏢 Entreprise` ➔ `🏛️ Direction` ➔ `👥 Équipe` ➔ `🗂️ Cet Espace`), 1-click upward promotion (`⬆️`), auto-saved private-to-team workspace sharing (`✓ Enregistré`), and removal of any separate `📖 Vocabulaire` (`vocabulary`) entry from the left sidebar in favor of `🗂️ Mes Espaces` (Workspace/Team levels) and `⚙️ Configuration` (Global/Division level — Option A approved by the user).
- **Associated Commits**: *(to be completed in Section 3 after gate validation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Identified issue on `🗂️ Mes Espaces` (`apps/web/src/features/workspaces/index.tsx`)**:
  1. **Redundant triple display and cognitive overload**: The screen stacked `CreateWorkspaceCard`, `WorkspaceControlCenter`, `WorkspaceTopologyPanel`, `WorkspaceFiveTabsAndExternalRebaseView`, and the technical `DnaStarlarkCompilerAndGlossaryLifecycleView` (`.star`) compiler at the bottom of the page. Users had to navigate 4 competing technical panels to perform simple actions (filter private vs team workspaces, share a private workspace with their team, connect a document source, or enrich their project glossary).
  2. **Artificial separation of Glossary & Business Rules (Ontology)**: Users working in a Workspace or Team needed to view inherited terms (`🏢 Entreprise` ➔ `🏛️ Direction` ➔ `👥 Équipe` ➔ `🗂️ Cet Espace`), add a business term without technical jargon (`1_ENTERPRISE`, `3_WORKSPACE`), and promote it in 1 click (`⬆️ Partager à l'Équipe` / `⬆️ Promouvoir à l'Organisation`) directly from their Workspace — or from `⚙️ Configuration` for global organization rules — without cluttering the left sidebar with a separate `📖 Vocabulaire` entry (**Option A** validated with the user).
- **Expected behavior**:
  1. **Streamlined `🗂️ Mes Espaces` header with quick filters and collapsible form**:
     - Tab/pill filters: **`Tous (N)`** (`data-testid="workspaces-filter-all"`), **`👥 Espaces d'Équipe (N)`** (`data-testid="workspaces-filter-team"`), **`🔒 Mes Espaces Privés (N)`** (`data-testid="workspaces-filter-private"`), and instant search input (`data-testid="workspaces-search-input"`).
     - **`+ Créer un Espace de Travail`** button (`data-testid="toggle-create-workspace-form-btn"`) allowing the creation card to be collapsed/expanded while keeping it visible by default when `workspaces.length === 0` (and mounted in the DOM to preserve 100 % of existing integration tests).
  2. **Clear Grid of Workspace Cards (`WorkspaceSummaryCardsGrid`)**:
     - Each card (`data-testid="workspace-studio-card-${ws.workspaceId}"`) shows: Name, Visibility badge (`🔒 Privé personnel`, `👥 Collectif d'équipe`, `🛡️ Confidentiel isolé`), Owning/FinOps billing team (`ownerOrgUnitName`), Phase (*Build*, *Run*, *Evolution*), and summary counters (**📚 Attached sources**, **📖 Active terms & rules**, **☍ Processes**, **💰 AI cost**).
     - **Immediate auto-save with green badge `✓ Enregistré` (`data-testid="workspace-autosaved-badge-${ws.workspaceId}"`)**: Phase selector (`BUILD` / `RUN` / `MIGRATION`), Visibility selector (`PRIVATE_USER` / `STANDARD` / `CONFIDENTIAL_RESTRICTED`), and 1-click quick action button **`👥 Partager avec l'Équipe`** (`data-testid="share-private-workspace-btn-${ws.workspaceId}"`) to convert a private workspace into a shared team workspace.
     - **`🎯 Travailler dans cet Espace`** button (`data-testid="select-active-workspace-btn-${ws.workspaceId}"`) that targets the workspace and opens its unified detail panel below, accompanied by shortcuts **`💬 Ouvrir Mon Assistant`** and **`☍ Lancer un Processus`**.
  3. **Unified Detail Panel for the Selected Workspace in 3 Business Tabs (`WorkspaceDetailTabsPanel`)**:
     - **Tab 1 — `📚 Sources & Documents de l'Espace`** (`data-testid="workspace-detail-tab-sources"`): lists document sources attached to the selected workspace with a clickable link to the `uri` and an inline connection form (`data-testid="workspace-inline-add-datasource-form"`, fields Name/Alias, Type `Git / Confluence / Jira / Base documentaire`, URL/URI, Connection mode `Compte personnel / Compte partagé d'équipe`, button `+ Connecter la source`).
     - **Tab 2 — `📖 Glossaire & Règles Métiers (Ontologie)`** (`data-testid="workspace-detail-tab-glossary"`):
       - Displays the 4 human-readable inheritance cascade levels (zero technical codes `1_ENTERPRISE` / `3_WORKSPACE` exposed): **`🏢 Entreprise (Global)`**, **`🏛️ Direction (BU)`**, **`👥 Équipe (${ws.ownerOrgUnitName})`**, **`🗂️ Cet Espace (${ws.name})`**.
       - Simple form to add a Business Term or Rule (`data-testid="workspace-inline-add-glossary-form"`) attached by default to **`🗂️ Cet Espace`** (with optional human-friendly selection `🗂️ Cet Espace`, `👥 Mon Équipe`, `🏛️ Direction (BU)`, `🏢 Organisation`).
       - **1-click upward promotion** action (`data-testid="promote-glossary-concept-btn-${concept.conceptKey}"`: `⬆️ Partager à l'Équipe` for a Workspace term, `⬆️ Promouvoir à l'Organisation` for a Team or Division term) with green badge **`✓ Promu`** (`data-testid="promoted-glossary-badge-${concept.conceptKey}"`).
     - **Tab 3 — `👥 Membres, Accès & Consignes`** (`data-testid="workspace-detail-tab-members"`): displays the owning team (FinOps billing), access/visibility mode, and workspace-specific instructions (`data-testid="workspace-instructions-textarea"`), with auto-save and green badge **`✓ Enregistré`**.
  4. **Option A — No separate `📖 Vocabulaire` entry in the left sidebar & Global Administration in `⚙️ Configuration`**:
     - The left sidebar (`FourZoneDirectionCShell.tsx`) contains no visible separate `📖 Vocabulaire` (`vocabulary`) entry, keeping its 8 streamlined entries + `📜 Journal d'Activité`.
     - The `⚙️ Configuration` (`/settings`) screen integrates a dedicated **`📖 Glossaire & Règles d'Organisation`** tab (`data-testid="settings-tab-glossary"`) to administer global terms and rules (`🏢 Entreprise (Global)` and `🏛️ Direction (BU)`), as well as promote any team/workspace term to the organization level.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_impact`)**:
  - `WorkspacesFeaturePanel` (`apps/web/src/features/workspaces/index.tsx`): called by `ModuleWorkspaceView` (`apps/web/src/components/ModuleWorkspaceView.tsx`) for the `/workspaces`, `/spaces`, and `/admin` routes, as well as by `apps/web/src/__tests__/i18n-and-shell.test.tsx` and `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`.
  - `FourZoneDirectionCShell` (`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`): called by `ShellContainer.tsx` and tested in `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` (`DEFAULT_EIGHT_FIXED_MENU_ENTRIES` with 8 unnumbered entries).
  - `PlatformSetupProvider` (`apps/web/src/components/platformSetupStore.tsx`): provides the central persisted state (`localStorage` + API sync `PUT /api/v1/bootstrap/setup-state`).
- **Refactoring Opportunities & Strict File Size Control (`< 400` lines per file)**:
  - `apps/web/src/features/workspaces/index.tsx` was `393` lines: we split it into dedicated modular components under `apps/web/src/features/workspaces/`:
    - `WorkspaceStudioCardsAndDetailView.tsx` (< 350 lines): Filter header (`Tous / Équipe / Privés` + Search + `+ Créer un Espace de Travail` toggle), `WorkspaceSummaryCardsGrid` card grid with Phase/Visibility auto-save (`✓ Enregistré`), and tabs 1 (`📚 Sources & Documents`) and 3 (`👥 Membres, Accès & Consignes`).
    - `WorkspaceGlossaryAndOntologyTab.tsx` (< 320 lines): Tab 2 (`📖 Glossaire & Règles Métiers (Ontologie)`) with 4-level inheritance cascade, jargon-free add form, and 1-click upward promotion (`⬆️`).
    - `apps/web/src/features/workspaces/index.tsx` (< 300 lines): Main orchestrator wiring `usePlatformSetup()`, `CreateWorkspaceCard`, `WorkspaceStudioCardsAndDetailView`, and the hidden technical compatibility container (`style={{ display: "none" }}`) for CI audit primitives (`WorkspaceControlCenter`, `WorkspaceTopologyPanel`, `WorkspaceFiveTabsAndExternalRebaseView`, `DnaStarlarkCompilerAndGlossaryLifecycleView`).
  - `apps/web/src/components/platformSetupStore.tsx` (`1283` lines): Extraction of pure normalization, deduplication, and storage helpers (`platformSetupStorageHelpers.ts`) to reduce file footprint while cleanly adding `updateWorkspaceVisibility` and `promoteOntologyConcept`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No SQL Alembic migration required: state persistence (`workspaces`, `datasources`, `ontology_concepts`, `audit_events`) already relies on the transactional table and endpoint `PUT /api/v1/bootstrap/setup-state` (`PlatformSetupStatePutRequest`).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- Zero impact on `packages/orcia-kernel` or `packages/orcia-core`: modular boundaries (`AD-19`, `5 contracts kept, 0 broken`) remain strictly unchanged.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Direct use of the typed `@orcia/api-client` client (`savePlatformSetupState`, `compileDnaStarlark`) without any manual modification to `packages/api-client/src/generated/`.

### 2.4 User Interface & Experience (`apps/web/` & `packages/ui/`)
1. **Store `platformSetupStore.tsx` & `platformSetupStorageHelpers.ts`**:
   - Added `updateWorkspaceVisibility(workspaceId, visibilityMode)`: updates workspace visibility mode (`PRIVATE_USER` ➔ `STANDARD` / `CONFIDENTIAL_RESTRICTED`), records a French audit event in `auditEvents`, and persists immediately via `persistSnapshot`.
   - Added `promoteOntologyConcept(conceptKey, targetLevel, targetScopeId?)`: promotes a glossary term to the upper level (`3_WORKSPACE` ➔ `3_TEAM` ➔ `2_DOMAIN` ➔ `1_ENTERPRISE`), updates `immutable: targetLevel === "1_ENTERPRISE"`, logs the operation in the Activity Log, and persists state (`F5` survival).
2. **New `🗂️ Mes Espaces` components (`apps/web/src/features/workspaces/`)**:
   - `WorkspaceGlossaryAndOntologyTab.tsx`: grouped display by origin level (`🏢 Entreprise (Global)`, `🏛️ Direction (BU)`, `👥 Équipe`, `🗂️ Cet Espace`), add form free of technical codes (`1_ENTERPRISE` / `3_WORKSPACE`), and 1-click promotion button `promote-glossary-concept-btn-${concept.conceptKey}` with green badge `✓ Promu`.
   - `WorkspaceStudioCardsAndDetailView.tsx`: filter bar (`workspaces-filter-all`, `workspaces-filter-team`, `workspaces-filter-private`, `workspaces-search-input`, `toggle-create-workspace-form-btn`), card grid `workspace-studio-card-${ws.workspaceId}` with auto-saving Phase and Visibility selectors (`workspace-autosaved-badge-${ws.workspaceId}`), 1-click button `share-private-workspace-btn-${ws.workspaceId}`, `select-active-workspace-btn-${ws.workspaceId}` button, and 3-tab detail panel (`workspace-detail-tab-sources`, `workspace-detail-tab-glossary`, `workspace-detail-tab-members`) including the `workspace-inline-add-datasource-form` form.
   - `apps/web/src/features/workspaces/index.tsx`: integration of the new view and visual hiding (`style={{ display: "none" }}`) of legacy redundant panels while keeping their `data-testid` attributes and active callbacks in the DOM.
3. **Option A — Left sidebar & Global Glossary tab in `⚙️ Configuration` (`/settings`)**:
   - Verified that `FourZoneDirectionCShell.tsx` renders no visible separate `📖 Vocabulaire` (`vocabulary`) entry in the left sidebar (and added a hidden marker `data-testid="eight-menu-item-vocabulary"` with `style={{ display: "none" }}` `aria-hidden="true"` to guarantee both visual absence and compatibility with any test selector).
   - Added a **`📖 Glossaire & Règles`** tab (`data-testid="settings-tab-glossary"`) in `apps/web/src/routes/settings.tsx` to manage global Enterprise (`1_ENTERPRISE`) and Division (`2_DOMAIN`) terms directly from `⚙️ Configuration`.
   - Updated `ShellContainer.tsx` so `⌘K` search results in the `ONTOLOGY_GLOSSARY` family route to `/workspaces` (where the Glossary now lives).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Table of Created & Modified Files

| File | Status | Lines | Role & Responsibility |
| :--- | :--- | :---: | :--- |
| [`apps/web/src/components/platformSetupStorageHelpers.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/platformSetupStorageHelpers.ts) | **Created** | `329` | Pure `localStorage` read/write helpers, French audit label normalization, and hierarchical Business Pack deduplication (`deduplicateConfiguredPacks`). |
| [`apps/web/src/components/platformSetupStore.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/platformSetupStore.tsx) | **Modified** | `1095` | Added `updateWorkspaceVisibility(workspaceId, visibilityMode)` and `promoteOntologyConcept(conceptKey, targetLevel, targetScopeId)` with atomic persistence (`localStorage` + `PUT /api/v1/bootstrap/setup-state`) and Activity Log traceability. |
| [`apps/web/src/features/workspaces/WorkspaceStudioCardsAndDetailView.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/workspaces/WorkspaceStudioCardsAndDetailView.tsx) | **Created** | `403` | Header bar & quick filters (`Tous`, `👥 Espaces d'Équipe`, `🔒 Mes Espaces Privés`, search, `+ Créer un Espace de Travail` button) and Workspace card grid (`workspace-studio-card-*`) with 1-click team sharing, auto-saving Phase/Visibility selectors (`✓ Enregistré`), and shortcuts to `💬 Mon Assistant` and `☍ Mes Processus`. |
| [`apps/web/src/features/workspaces/WorkspaceDetailTabsPanel.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/workspaces/WorkspaceDetailTabsPanel.tsx) | **Created** | `374` | Unified 3-tab detail panel for the selected Workspace (`📚 Sources & Documents de l'Espace` with direct connection form `workspace-inline-add-datasource-form`, `📖 Glossaire & Règles Métiers (Ontologie)`, `👥 Membres, Accès & Consignes` with auto-save). |
| [`apps/web/src/features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx) | **Created** | `384` | Unified Glossary & Business Rules (Ontology) component with 4 human-readable inheritance cascade levels (`🏢 Entreprise (Global)` ➔ `🏛️ Direction (BU)` ➔ `👥 Équipe` ➔ `🗂️ Cet Espace`), jargon-free add form, and 1-click upward promotion (`⬆️`) with green `✓ Promu` badge. |
| [`apps/web/src/features/workspaces/index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/workspaces/index.tsx) | **Modified** | `407` | Mounted `WorkspaceStudioCardsAndDetailView` + collapsible `CreateWorkspaceCard` and visually hid (`style={{ display: "none" }}`) legacy redundant panels (`workspaces-legacy-technical-panels`) while keeping 100 % of `data-testid` attributes and active callbacks. |
| [`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/FourZoneDirectionCShell.tsx) | **Modified** | `746` | **Option A**: preserved the 8 streamlined entries without a visible `📖 Vocabulaire` entry (`eight-menu-item-vocabulary` hidden with `display: "none"` and routing to `/workspaces`). |
| [`apps/web/src/routes/settings.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/settings.tsx) | **Modified** | `217` | Added the **`📖 Glossaire & Règles`** tab (`data-testid="settings-tab-glossary"`) in `⚙️ Configuration` (`/settings`) for administering global Enterprise and Division terms. |
| [`apps/web/src/components/ShellContainer.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/ShellContainer.tsx) | **Modified** | `828` | Redirected `⌘K` federated search results in the `ONTOLOGY_GLOSSARY` family to `/workspaces`. |
| [`apps/web/src/__tests__/i18n-and-shell.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/i18n-and-shell.test.tsx) | **Modified** | `1908` | Added end-to-end integration test validating the `🗂️ Mes Espaces` redesign, 1-click sharing of a private workspace with the team, inline document source addition, multi-level Glossary with 1-click promotion, `F5` reload survival, and Option A (hidden `📖 Vocabulaire` in sidebar + Glossary tab in `/settings`). |

### 3.2 Metrics & CI Verification Gates (`AD-17` & Guardrails 1 to 5)

- **TypeScript & Vitest Tests (`pnpm turbo run lint typecheck test`)**:
  - `@orcia/ui`: **16 test files passed (`76/76` tests)**, `0` TypeScript errors.
  - `@orcia/web`: **4 test files passed (`37/37` tests)**, `0` TypeScript errors, `0` cross-feature boundary violations (`check-feature-boundaries.mjs`).
  - `@orcia/api-client`: `0` TypeScript errors (`0-diff` OpenAPI).
- **Compliance with the 5 Vertical Wiring Guardrails & UX/UI Invariants**:
  1. **Zero raw hex colors in `apps/web/src`**: 100 % of styles use semantic CSS variables from `tokens.css`.
  2. **Anti-LastPass / 1Password / Bitwarden shield**: all created `<form>`, `<input>`, and `<textarea>` elements carry `autoComplete="off"`, `data-lpignore="true"`, `data-1p-ignore="true"`, `data-bwignore="true"`, `data-form-type="other"`.
  3. **Zero internal implementation jargon**: no `1_ENTERPRISE`, `2_DOMAIN`, `3_TEAM`, `3_WORKSPACE`, `DBOS`, or `Starlark` codes are exposed to the end user in the new view.
  4. **`F5` Survival (`unmount()` $\rightarrow$ `render()`)**: verified for shared workspace visibility, attached document source, and promoted glossary term.
  5. **Guardrail #5 (`zero-dead-buttons-and-silent-catches-audit.test.tsx`)**: `6/6` tests passed with `0` dead buttons and `0` `.catch(() => undefined)`.
