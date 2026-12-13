# 2026-11-05 — Dialogue: Sally (UX/UI) & Winston (Architect): Process Studio Redesign, Business Clarification, Contextual Help (`ⓘ`) & Direct Access in `☍ My Processes` (`/processes`)

> **File Naming Convention (Mandatory — created BEFORE any code modification)** :
> - Adjustment request, fix, or out-of-Story enhancement: `docs/implementation-artifacts/tech-lead-reports/2026-11-05-refonte-atelier-processus-clair-aide-contextuelle-et-menu-processus-tech-lead-report.md`

- **Date** : 2026-11-05
- **Story / Sprint Key** : `2026-11-05-refonte-atelier-processus-clair-aide-contextuelle-et-menu-processus` (`Post-Epic 12` / `UX/UI & Process Architecture Adjustment`)
- **Author / Context** : **Sally (`bmad-agent-ux-designer`)** & **Winston (`bmad-agent-architect`)** pair — Resolution of user feedback on the "Process Studio" tab (`/settings` vs. `/processes`), complete removal of raw English jargon and cryptic counters (`PUBLISHED`, `DRAFT`, `TRASH`, `ACTIVE_RUNS`, `PAUSED_ARBITRATION`, `(0p / 0s)`, `e3b0c44298fc`), addition of `ⓘ` contextual help icons (`ContextualInfoTriggerButton`), and direct mounting of the simplified studio inside `☍ My Processes` (`/processes`).
- **Associated Commits** : `in progress`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context, Problem Statement & Structured Dialogue Between Sally (UX/UI) and Winston (Architect)

The user shared a screenshot of the **`Process Studio`** tab in **`Platform & Organization Configuration` (`/settings`)** and wrote:
> *"I don't understand what this screen is for? Is this the screen to build new workflows? If so, why isn't it in Processes? No help with round `i` icon. Too much information to fill in without explanation. Too abstruse."*

Below is the analysis and design dialogue between **🎨 Sally (`bmad-agent-ux-designer`)** and **🏛️ Winston (`bmad-agent-architect`)** addressing the user's legitimate questions point by point:

---

#### Question 1 — "What is this screen for? Is this the screen to build new workflows? If so, why isn't it in Processes?"

- **🏛️ Winston (System Architect)** :
  > "The user has spotted a historical navigation architecture inconsistency between Epic 8 and Epics 9/12:
  > 1. During Story 8.5 (`Epic 8`), the 8-entry sidebar did not yet exist in its final form and the process template editor had been placed in the 5th tab of `/settings` (`Process Studio`).
  > 2. Later, during Epics 9 and 12, we introduced the dedicated menu entry **`☍ My Processes`** (`/processes`, rendered by `GatesFeaturePanel` in `apps/web/src/features/gates/index.tsx`), yet it only showed an empty banner pointing back to `/settings` alongside advanced Business Pack tools!
  > **Result**: a user wanting to create, browse, or launch business processes naturally clicks **`☍ My Processes`** (`/processes`) and doesn't find the process creation studio, while `/settings` hosts an isolated technical form."
- **🎨 Sally (UX Designer & UI Specialist)** :
  > "Following our **Core UX Rules #1 (User-Centered)** and **#2 (Simplicity — 1 module = 1 clear intent)**:
  > - **The natural place to design and manage processes is `☍ My Processes` (`/processes`)**! We place the new unified, crystal-clear **`SimplifiedProcessBuilderSection`** component directly at the top of that screen.
  > - And in **`Configuration` (`/settings`, `Process Studio` tab)**, we display that same simplified component preceded by a clear orientation banner with a direct-access button **`Open in ☍ My Processes`** (`navigateToRoute("/processes")`), immediately guiding the user while maintaining 100% backward compatibility with existing journeys."

---

#### Question 2 — "Why was this screen so abstruse (too much information without explanation, raw English, incomprehensible counters)?"

- **🎨 Sally (UX Designer & UI Specialist)** :
  > "In the user's screenshot, the previous assembly (`WorkflowTopGovernanceBar` + raw form + `LayersInspectorPopover`) violated our **3 Mandatory User-Centered Microcopy Rules**:
  > 1. **Raw uppercase English status badges**: `PUBLISHED 0`, `DRAFT 0`, `TRASH 0`, `ACTIVE_RUNS 0`, `PAUSED_ARBITRATION 0`, `ON` — incomprehensible to a French-speaking business user.
  > 2. **Cryptic counters and hashes**: `e3b0c44298fc` (a fragment of an empty SHA-256 hash!) and `(0p / 0s)` (meant to stand for '0 parameters / 0 sections').
  > 3. **Internal implementation jargon**: *"Workflow key"*, *"Required parameters (csv)"*, *"Markdown sections (csv)"*, *"Workflow system pre-prompt"*, *"Sub-Workflow Layers Inspector"*.
  > 4. **No hierarchy or explanation**: 5 fields juxtaposed on a single line without explicit `<label>` elements, forcing the user to guess what to type.
  >
  > **Our UX/UI redesign in `SimplifiedProcessBuilderSection.tsx`**:
  > - **Zero raw English badges or cryptic counters**: we replace the technical bar with clear localized summary counters (**`Published`**, **`Drafts`**) and a readable status selector (**`Draft (in preparation)`** / **`Published (ready for use)`**).
  > - **A guided 3-step self-explanatory flow (< 2 seconds)**:
  >   - **Step 1 — Process Identity**: **Process Name** (e.g., *"Supplier contract review"*) with automatic generation of the technical identifier (`workflow-key-input` pre-filled automatically from the title or freely editable).
  >   - **Step 2 — Objective and instructions given to agents** (`workflow-preprompt-textarea`, accompanied by its **`ⓘ`** icon `workflows-instructions`): simply describe in natural language what the process should accomplish.
  >   - **Step 3 — Launch inputs and deliverable structure (optional)** (`workflow-params-input` = *Information requested at launch*, `workflow-sections-input` = *Expected sections in the final document*, accompanied by its **`ⓘ`** icon `workflows-deliverable-contract`).
  > - **The 3 major standard process steps** (with **`ⓘ`** icon `workflows-steps-layers` and localized **`Active` / `Skipped`** buttons):
  >   1. *1. Collection of documents and context*
  >   2. *2. Agent analysis and cross-verification*
  >   3. *3. Final human validation of the deliverable*
  > - **Clear list of saved processes** right below, showing the title, status (`Published` / `Draft`), expected sections, and active steps."

---

#### Question 3 — "No help with round `ⓘ` icon"

- **🎨 Sally (UX/UI)** & **🏛️ Winston (Architect)** :
  > "In accordance with **Mandatory Rule #3 (Zero wall-of-text explanations in the workspace — Systematic referral via `ⓘ` `ContextualInfoTriggerButton` to the right contextual help column)**, we add **4 `ⓘ` triggers** in `SimplifiedProcessBuilderSection.tsx` and their corresponding sections in `apps/web/src/components/contextualHelpCatalog.ts` (available both on `/settings` AND on `/processes`):
  > 1. `workflows-overview` (*What is the Process Studio for?*) next to the main heading;
  > 2. `workflows-instructions` (*How to write the process objective and instructions?*) next to Step 2;
  > 3. `workflows-deliverable-contract` (*Launch inputs and final deliverable sections — optional*) next to Step 3;
  > 4. `workflows-steps-layers` (*The 3 main execution steps of a process*) next to the key steps panel."

---

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)** :
  - `GatesFeaturePanel` (`Function:apps/web/src/features/gates/index.tsx:GatesFeaturePanel`) :
    - `risk: LOW`, `impactedCount: 16` (`d=1`: `ModuleWorkspaceView.tsx`; `d=2`: TanStack Router routes `/processes` and `/gates`).
  - `buildContextualHelpArticle` (`Function:apps/web/src/components/contextualHelpCatalog.ts:buildContextualHelpArticle`) :
    - `risk: LOW`, `impactedCount: 3` (`d=1`: `InnerShellContainer` in `ShellContainer.tsx`; `d=2`: `ShellContainer`).
- **Factorization Opportunities (`DRY`) & Size Control (`< 300–400 lines`)** :
  - Created the shared component [`apps/web/src/components/SimplifiedProcessBuilderSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/SimplifiedProcessBuilderSection.tsx) (`< 300 lines`) reused both in `apps/web/src/features/gates/index.tsx` (`/processes`) and in `apps/web/src/routes/SettingsSecondaryTabsSection.tsx` (`/settings`, `activeTab === "workflows"` branch).
  - Simultaneously reduced the size of `SettingsSecondaryTabsSection.tsx` (removed 80 lines of inline form replaced by `<SimplifiedProcessBuilderSection />`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No Alembic migration required: PostgreSQL 18 persistence for processes (`workflows` in `platform_setup_state` + `catalog_items` via `upsertWorkflow` in `platformSetupStore.tsx`) is already wired end-to-end and survives `F5` reload.

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- No changes required in `packages/orcia-core` or `apps/worker`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No changes required on OpenAPI contracts (`0-diff`).

### 2.4 User Interface & Experience (`apps/web/`)
1. **Creation of [`apps/web/src/components/SimplifiedProcessBuilderSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/SimplifiedProcessBuilderSection.tsx)** (`< 300 lines`) :
   - Clear header with explicit title, one-sentence summary of the screen's purpose, and `ⓘ` button (`contextual-info-trigger-workflows-overview`).
   - Optional banner (when displayed from `/settings`) enabling 1-click navigation to `☍ My Processes` (`/processes`).
   - Localized summary counters (`Published`, `Drafts`) without any raw English badges (`PUBLISHED`, `DRAFT`, `TRASH`, `ACTIVE_RUNS`, `PAUSED_ARBITRATION`, `(0p / 0s)`).
   - Guided 3-step form (`data-testid="create-workflow-form"`) preserving all expected `data-testid` attributes (`workflow-title-input`, `workflow-key-input`, `workflow-preprompt-textarea`, `workflow-params-input`, `workflow-sections-input`, `save-workflow-btn`) with automatic identifier generation if `workflow-key-input` is left empty.
   - Clear selection of the 3 major process execution steps with `ⓘ` button (`contextual-info-trigger-workflows-steps-layers`) and `Active` / `Skipped` states.
   - Saved processes list (`workflow-saved-list`) allowing immediate viewing of each created process and toggling its status (`Draft` / `Published`).
2. **Enrichment of [`apps/web/src/components/contextualHelpCatalog.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/contextualHelpCatalog.ts)** :
   - Added the 4 contextual help sections (`workflows-overview`, `workflows-instructions`, `workflows-deliverable-contract`, `workflows-steps-layers`) in French and English, accessible from both `/settings` and `/processes` (`☍ My Processes`).
3. **Mounting in [`apps/web/src/features/gates/index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/gates/index.tsx) (`/processes`) and [`apps/web/src/routes/SettingsSecondaryTabsSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsSecondaryTabsSection.tsx) (`/settings`)** :
   - Mounted `<SimplifiedProcessBuilderSection />` at the top of `GatesFeaturePanel` (`/processes`).
   - Replaced the `if (activeTab === "workflows")` block (lines 287–370 of `SettingsSecondaryTabsSection.tsx`) with `<SimplifiedProcessBuilderSection />`.
4. **Unit and integration tests in [`apps/web/src/__tests__/i18n-and-shell.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/i18n-and-shell.test.tsx)** :
   - Verified direct presence of the Process Studio in `/processes` (`☍ My Processes`).
   - Verified total absence of raw English badges (`PUBLISHED`, `DRAFT`, `TRASH`, `ACTIVE_RUNS`, `PAUSED_ARBITRATION`, `(0p / 0s)`).
   - Verified opening of the right contextual help column and highlighting of `help-section-workflows-overview`, `help-section-workflows-instructions`, `help-section-workflows-deliverable-contract`, and `help-section-workflows-steps-layers` when clicking their respective `ⓘ` buttons.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| [`apps/web/src/components/SimplifiedProcessBuilderSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/SimplifiedProcessBuilderSection.tsx) | Creation (`288 lines`) | Unified component for creating and managing business processes (`< 300 lines`): zero raw English badges (`PUBLISHED`, `DRAFT`, `TRASH`, `ACTIVE_RUNS`, `PAUSED_ARBITRATION`, `(0p / 0s)`), guided 3-step flow with automatic technical identifier generation from the title, clear selection of the 3 major execution steps (`✓ Active step` / `Skipped step`), saved processes list, and 4 `ⓘ` contextual help triggers (`workflows-overview`, `workflows-instructions`, `workflows-deliverable-contract`, `workflows-steps-layers`). |
| [`apps/web/src/features/gates/index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/gates/index.tsx) | Modification (`116 lines`) | Direct mounting of `<SimplifiedProcessBuilderSection />` at the top of the `☍ My Processes` (`/processes`) screen so the user immediately finds the process creation and management studio in the dedicated menu. |
| [`apps/web/src/routes/SettingsSecondaryTabsSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsSecondaryTabsSection.tsx) | Refactoring (`397 -> 342 lines`) | Replaced the old technical form and `WorkflowTopGovernanceBar` / `LayersInspectorPopover` bars in the `if (activeTab === "workflows")` branch with `<SimplifiedProcessBuilderSection />`. |
| [`apps/web/src/components/contextualHelpCatalog.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/contextualHelpCatalog.ts) | Modification (`392 lines`) | Added the 4 dedicated contextual help sections (`workflows-overview`, `workflows-instructions`, `workflows-deliverable-contract`, `workflows-steps-layers`) in French and English, active on both `/processes` and `/settings`. |
| [`apps/web/src/__tests__/i18n-and-shell.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/i18n-and-shell.test.tsx) | Modification (`926 lines`) | Added automated checks on `/processes`: direct presence of the Process Studio, total absence of raw English badges and cryptic counters, targeted opening of the right contextual help column on `ⓘ` click, and process creation by simply entering a title with auto-generated identifier. |
| [`docs/implementation-artifacts/tech-lead-reports/README.md`](file:///home/romain/Documents/Projects/ORCIA/docs/implementation-artifacts/tech-lead-reports/README.md) | Modification | Indexed the Tech Lead report in the general index. |

### 3.2 Quantitative Results, Metrics & Quality
- **File Sizes (`< 400 lines`)** :
  - `apps/web/src/components/SimplifiedProcessBuilderSection.tsx` : `288 lines` (`< 300 lines`)
  - `apps/web/src/features/gates/index.tsx` : `116 lines`
  - `apps/web/src/routes/SettingsSecondaryTabsSection.tsx` : `342 lines` (down from `397 lines` before refactoring)
  - `apps/web/src/components/contextualHelpCatalog.ts` : `392 lines` (`< 400 lines`)
- **Static Quality & Architecture** :
  - `pnpm turbo run lint typecheck test` : `9/9 tasks successful` (`18/18` Vitest tests in `@orcia/web`, `8/8` in `@orcia/api-client`, `34/34` in `@orcia/ui`, `0 error` TypeScript, `0` cross-feature boundary violations).
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .` : `All checks passed! (515 files already formatted)`.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py` : `{"ok": true, "spine": "ARCHITECTURE-SPINE.md", "total_findings": 0}`.

### 3.3 Validation & Test Procedure (5 `AD-17` Layers + 4 Vertical Wiring Guardrails)
- **Layer 1 & 5 — Unit Tests, UI Integration & `F5` Survival (`Vitest`)** :
  - Verified that Process Studio (`settings-workflows-section`) is directly displayed at the top of `/processes` (`☍ My Processes`) AND in `/settings` (`Process Studio` tab).
  - Verified that no raw English badge or cryptic counter (`PUBLISHED 0`, `DRAFT 0`, `TRASH 0`, `ACTIVE_RUNS`, `PAUSED_ARBITRATION`, `(0p / 0s)`, `e3b0c44298fc`) appears in the UI.
  - Verified that the `ⓘ` buttons (`contextual-info-trigger-workflows-overview`, `contextual-info-trigger-workflows-instructions`, `contextual-info-trigger-workflows-deliverable-contract`) open the right contextual help column (`four-zone-contextual-help-column`) and activate the corresponding explanatory section (`data-active="true"`).
  - Verified creation of a process by entering only its title (*"Supplier contract review"*) with automatic key generation (`revue-de-contrat-fournisseur` / slugified key) and full survival across `F5` reload (`unmount()` $\rightarrow$ `render()`).
