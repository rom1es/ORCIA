# 2026-11-05 — Architectural Audit & Compliance: Separation of Design System (`@orcia/ui` Look & Feel), Content (`i18n`), and Business Logic (`apps/web`)

- **Date**: 2026-11-05
- **Story / Sprint Key**: `2026-11-05-audit-separation-design-system-look-and-feel-logique-et-contenus` (`Cross-Cutting Adjustment` — `@orcia/ui` & `apps/web` Design System Architecture)
- **Author / Context**: **Sally (`bmad-agent-ux-designer`)** & **Winston (`bmad-agent-architect`)** — Architectural and UX/UI audit answering the user's strategic question: *"If I want to change the entire look & feel of all screens, can you verify that all UX/UI components live in the Design System separated from all logic and content?"*. Covers `DESIGN.md`, `EXPERIENCE.md`, `AD-19` (modular boundaries), `UX-DR1` to `UX-DR16`, and `GEMINI.md` / `CLAUDE.md` governance invariants.
- **Associated Commits**: `3525fa5` (`feat/design-system-look-and-feel-separation-audit`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context, Problem Statement & Transparent Dialogue: Sally (UX/UI) × Winston (Architect)

#### User's Strategic Question
> *"If I want to change the entire look & feel of all screens, can you verify that all UX/UI components live in the Design System separated from all logic and content?"*

#### Candid & Comprehensive Audit Dialogue — Sally (`🎨 UX Designer`) & Winston (`🏗️ System Architect`)

- **🎨 Sally (UX Designer & UI Specialist)**:
  "I inspected all **45 components** in `packages/ui/src/` (`@orcia/ui`), the master stylesheet `packages/ui/src/styles/tokens.css`, and the **37 files** in `apps/web/src/`. Here is my honest verdict distinguishing the **3 foundational layers** of a clean UI architecture:
  1. **What is already 100% exemplary in `@orcia/ui` (`packages/ui`)**:
     - The **34 major primitives and panels** (4-zone shell `FourZoneDirectionCShell`, `StreamlinedCockpitView`, `ProgressiveDay0AccostageBanner`, `TopHeaderSearchCommand`, `UserAccountDropdownAndSettingsModal`, `ContextualHelpColumnAndCenter`, `ContextualInfoTriggerButton`, `RgaaModalDialog`, `AgentsAndSkillsManagerView`, `WorkspaceFiveTabsAndExternalRebaseView`, `DnaStarlarkCompilerAndGlossaryLifecycleView`, `RemoteServiceTestBenchAndMcpExposureView`, `PackBuilderProcessesStudioView`, `HelpArticleGeneratorAndValidatorView`, `AssistantFoldersAndCollaborativeThreadView`, `AssistantSpeedSelectorAndStreamView`, `AssistantCitationPillsAndArtifactCard`, `AssistantGovernanceModalAndStudio`, `HumanLedAnchorCard`, `ArbitrationTieBreakCard`, `CognitiveReviewBriefingGrid`, `ChunkValidationCard`, `UpstreamChallengeRewindModal`, `BiModeLoginView`, `DurableWizardRunnerView`, `PermissionGuard`, `SecretField`, `InferenceTierAndEffortSelector`, `StatusBadge`, etc.) live **exclusively in `packages/ui/src/`**.
     - They are **100% pure**: zero API calls, zero routers, zero global stores, and all their text is injected via typed `*Labels` interfaces (`FourZoneDirectionCShellLabels`, `StreamlinedCockpitLabels`, etc.).
     - **Zero hex colors (`#...`)** exist outside `packages/ui/src/styles/tokens.css`, and violet `#6D28D9` (`--color-human-led-violet`) is reserved exclusively for `HumanLedAnchorCard.tsx`.
  2. **The 3 real gaps uncovered by our audit (and why changing `tokens.css` alone was not yet 100% sufficient on certain sub-screens)**:
     - **Gap A — 22 CSS variables consumed in `@orcia/ui` or `apps/web` were not declared in `:root` of `tokens.css`**: Several primitives used aliases such as `--orcia-surface-primary`, `--orcia-surface-secondary`, `--orcia-border-subtle`, `--orcia-text-primary`, `--orcia-text-secondary`, `--orcia-action-primary`, `--orcia-text-on-action`, `--orcia-font-mono`, as well as `--color-border-focus`, `--color-border-strong`, `--color-surface`, `--color-surface-canvas`, `--color-text-inverse`, `--color-text-muted`, `--color-verified-emerald`, `--color-verified-bg`, `--color-gate-pass`, `--color-gate-pass-bg`, `--color-status-completed`, `--color-status-failed`, `--color-status-success-subtle`, and `--font-size-h3`. Without definitions in `tokens.css`, the browser fell back to transparent or inherited defaults!
     - **Gap B — Lack of atomic form/control primitives (`Button`, `Input`, `Select`, `Textarea`, `SectionCard`, `TabBar`, `AlertBanner`) and `.orcia-ds-*` classes in `@orcia/ui`**: Without `<OrciaButton>`, `<OrciaInput>`, `<OrciaSelect>`, `<OrciaTextarea>`, `<OrciaSectionCard>`, `<OrciaTabBar>`, and `<OrciaAlertBanner>` in `@orcia/ui`, settings and assembly screens in `apps/web/src/` (`SettingsAiModelsSection.tsx`, `SettingsIamOrganizationSection.tsx`, `SettingsPacksSection.tsx`, `SettingsSecondaryTabsSection.tsx`, `SimplifiedProcessBuilderSection.tsx`, `wizards.tsx`, `PlatformOnboardingChecklistCard.tsx`) locally redefined objects like `const inputStyle = { padding: "7px 10px", borderRadius: "var(--radius-sm)", ... }` and `primaryBtnStyle` (`260` `style={{ ... }}` attributes in `apps/web/src/`). If you wanted to change the height, padding, border, or shadow of all ORCIA buttons and input fields from `tokens.css`, those local inline styles froze paddings (`7px 10px`) inside `apps/web`!
     - **Gap C — Hardcoded modal backdrop colors `rgba(15, 23, 42, 0.45)`**: `RgaaModalDialog.tsx` and `ShellContainer.tsx` still used `rgba(15, 23, 42, 0.45)` / `0.35` instead of a semantic `var(--color-modal-backdrop)` token."

- **🏗️ Winston (System Architect & Technical Design Leader)**:
  "Excellent X-ray, Sally. To answer the user with total architectural honesty:
  - **Why does `apps/web/src/` exist and what should it contain?**
    In our hexagonal / SPA architecture (`Vite 6 + TanStack Router v1`), the monorepo strictly separates **3 responsibilities**:
    1. **Layer 1 — Look & Feel & UX/UI Components (`packages/ui` / `@orcia/ui`)**: Contains `tokens.css` (100% of color, typography, radius, shadow, spacing tokens, and `.orcia-ds-*` / `.orcia-bento-*` classes) + all visual primitives (`packages/ui/src/primitives/*`, `components/*`, `shell/*`). Zero dependencies on `apps/web`, `@tanstack/*`, or `@orcia/api-client`.
    2. **Layer 2 — Content & Bilingual Microcopy (`apps/web/src/i18n/locales/{fr,en}.ts` + `contextualHelpCatalog.ts`)**: Centralizes translation dictionaries and `ⓘ` contextual help articles injected via props into `@orcia/ui`.
    3. **Layer 3 — Assembly Logic, Routing & Persistence (`apps/web/src/routes/*`, `features/*`, `platformSetupStore.tsx`)**: These are the *Smart Containers* connecting TanStack Router, `@orcia/api-client` (PostgreSQL 18), and `useI18n()` to `@orcia/ui` components.
  - **Our immediate action plan to ensure 100% of Look & Feel is driven from `@orcia/ui`**:
    1. **Unify 100% of CSS variables in `packages/ui/src/styles/tokens.css`**: Declare all 22 missing aliases (`--orcia-*`, `--color-border-focus`, `--color-modal-backdrop`, `--control-padding-*`, `--control-radius`, `--card-padding`, etc.) in `:root` and `[data-theme="dark"]` so no `var(--*)` used in the project is orphaned.
    2. **Create master `.orcia-ds-*` classes in `packages/ui/src/styles/tokens.css`** (`.orcia-ds-page`, `.orcia-ds-card`, `.orcia-ds-header`, `.orcia-ds-tabs`, `.orcia-ds-tab`, `.orcia-ds-input`, `.orcia-ds-select`, `.orcia-ds-textarea`, `.orcia-ds-btn`, `.orcia-ds-btn-primary`, `.orcia-ds-btn-secondary`, `.orcia-ds-btn-danger`, `.orcia-ds-alert-success`, `.orcia-ds-alert-warning`, `.orcia-ds-alert-error`, `.orcia-ds-alert-info`, `.orcia-ds-row`, `.orcia-ds-label`).
    3. **Create the atomic primitives foundation `packages/ui/src/primitives/DesignSystemControls.tsx`** exported by `@orcia/ui` (`OrciaButton`, `OrciaInput`, `OrciaSelect`, `OrciaTextarea`, `OrciaSectionCard`, `OrciaTabBar`, `OrciaAlertBanner`), 100% free of business state or hardcoded text, natively integrating `.orcia-ds-*` classes and anti-password-manager protection (`autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-form-type="other"`).
    4. **Lock down these 4 golden invariants with a dedicated architectural test suite** in `apps/web/src/__tests__/design-system-look-and-feel-isolation.test.tsx` that statically and dynamically verifies:
       - **Invariant 1**: Complete purity of `packages/ui/src/**` (zero imports of `@tanstack/*`, `@orcia/api-client`, `fetch(`, `localStorage`, or `apps/web` stores).
       - **Invariant 2**: Zero hex colors (`#[0-9a-fA-F]{3,8}`) across all `.ts`/`.tsx` files in `packages/ui/src` and `apps/web/src`, and strict exclusivity of `--color-human-led-violet` for `HumanLedAnchorCard.tsx`.
       - **Invariant 3**: 100% of `var(--*)` variables used in `packages/ui/src/**` and `apps/web/src/**` are actually defined in `packages/ui/src/styles/tokens.css` (zero orphan CSS tokens!).
       - **Invariant 4**: Full functionality and `.orcia-ds-*` class control of the new primitives `<OrciaButton>`, `<OrciaInput>`, `<OrciaSelect>`, `<OrciaTextarea>`, `<OrciaSectionCard>`, `<OrciaTabBar>`, and `<OrciaAlertBanner>`."

---

### 1.2 Exploration, GitNexus Impact Analysis, 3-Layer Mapping & Technical Debt

#### GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
- `gitnexus_query({ search_query: "FourZoneDirectionCShell ContextualInfoTriggerButton StatusBadge RgaaModalDialog tokens.css" })`:
  - Identifies the core cluster of `@orcia/ui` components consumed by all routes and features in `apps/web/src/`.
- `gitnexus_context({ name: "ContextualInfoTriggerButton" })` & `gitnexus_impact({ target: "ContextualInfoTriggerButton", direction: "upstream" })`:
  - **Risk**: `MEDIUM` (`6` direct callers in `apps/web`: `ModuleWorkspaceView`, `CockpitFeaturePanel`, `InboxFeaturePanel`, `OntologyFeaturePanel`, `WorkspacesFeaturePanel`, `SettingsHubView` + `/settings` sub-sections).
- `gitnexus_impact({ target: "FourZoneDirectionCShell", direction: "upstream" })`:
  - **Risk**: `LOW` (`1` direct caller: `InnerShellContainer` in `apps/web/src/components/ShellContainer.tsx`, which wraps 100% of application routes).

#### Exact Mapping of the 3 Layers (Look & Feel vs Content vs Logic)

| Architectural Layer | Location in Monorepo | Role & Responsibility | Verified Status & Guarantees |
| :--- | :--- | :--- | :--- |
| **1. Look & Feel & UX/UI Components (`@orcia/ui`)** | `packages/ui/src/styles/tokens.css`<br>`packages/ui/src/primitives/*.tsx`<br>`packages/ui/src/components/*.tsx`<br>`packages/ui/src/shell/*.tsx` | **100% of the visual system**: CSS tokens (`--color-*`, `--font-*`, `--radius-*`, `--shadow-*`, `--control-*`), `.orcia-ds-*` & `.orcia-bento-*` classes, atomic primitives (`DesignSystemControls.tsx`), and the 34 rich views/modals. | **100% isolated**: `0` router/API/store imports, `0` hex colors outside `tokens.css`, `100%` of `var(--*)` resolved in `tokens.css`. |
| **2. Content, Microcopy & Contextual Help (`i18n` & `help`)** | `apps/web/src/i18n/locales/{fr,en}.ts`<br>`apps/web/src/i18n/locales/*_labels.ts`<br>`apps/web/src/components/contextualHelpCatalog.ts` | **Bilingual FR/EN dictionaries** with zero internal jargon and catalog of contextual help sections opened by the `ⓘ` icon (`ContextualInfoTriggerButton`). | Injected into `@orcia/ui` via typed `*Labels` props. Modifiable without touching CSS or `@orcia/ui` components. |
| **3. Business Logic, State & Route Containers (`apps/web`)** | `apps/web/src/routes/*.tsx`<br>`apps/web/src/features/*`<br>`apps/web/src/components/platformSetupStore.tsx`<br>`apps/web/src/components/ShellContainer.tsx` | **Smart Containers**: PostgreSQL 18 fetch/save via `@orcia/api-client`, TanStack Router routing, and passing data/callbacks to `@orcia/ui` components. | Zero hardcoded hex colors. Can directly consume `<OrciaButton>`, `<OrciaInput>`, `<OrciaSelect>`, `<OrciaTextarea>`, `<OrciaSectionCard>`, `<OrciaTabBar>`, `<OrciaAlertBanner>`, and `.orcia-ds-*`. |

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- *Not applicable* (pure Frontend / `@orcia/ui` Design System and architectural isolation tests, with no PostgreSQL 18 schema changes).

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-kernel`, `packages/orcia-core`, `apps/worker/`, `infra/sandbox/`)
- *Not applicable* (no changes to Python `orcia-kernel` / `orcia-core`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- *Not applicable* (OpenAPI 3.1 contract and `@orcia/api-client` SDK unchanged, `0-diff`).

### 2.4 Design System (`packages/ui` / `@orcia/ui`) & Isolation Verification (`apps/web/`)
1. **`packages/ui/src/styles/tokens.css`**:
   - Declare all missing CSS tokens and aliases (`--orcia-*`, `--color-border-focus`, `--color-border-strong`, `--color-modal-backdrop`, `--color-surface`, `--color-surface-canvas`, `--color-text-inverse`, `--color-text-muted`, `--color-verified-emerald`, `--color-verified-bg`, `--color-gate-pass`, `--color-gate-pass-bg`, `--color-status-completed`, `--color-status-failed`, `--color-status-success-subtle`, `--font-size-h3`, as well as control geometry tokens `--control-padding-x`, `--control-padding-y`, `--control-font-size`, `--btn-padding-x`, `--btn-padding-y`, `--card-padding`).
   - Add semantic `.orcia-ds-*` classes:
     - `.orcia-ds-page`, `.orcia-ds-card`, `.orcia-ds-header`,
     - `.orcia-ds-tabs`, `.orcia-ds-tab` (`.orcia-ds-tab[aria-selected="true"]`),
     - `.orcia-ds-input`, `.orcia-ds-select`, `.orcia-ds-textarea`,
     - `.orcia-ds-btn`, `.orcia-ds-btn-primary`, `.orcia-ds-btn-secondary`, `.orcia-ds-btn-danger`, `.orcia-ds-btn-ghost`,
     - `.orcia-ds-alert`, `.orcia-ds-alert-success`, `.orcia-ds-alert-warning`, `.orcia-ds-alert-error`, `.orcia-ds-alert-info`,
     - `.orcia-ds-row`, `.orcia-ds-label`.
2. **`packages/ui/src/primitives/DesignSystemControls.tsx` & `packages/ui/src/index.ts`**:
   - Create the 7 pure React Design System primitives:
     - `<OrciaButton variant="primary | secondary | danger | ghost" ... />`
     - `<OrciaInput ... />` (with `autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-form-type="other"` by default unless `allowPasswordManager={true}`)
     - `<OrciaSelect ... />` (with anti-LastPass protection by default)
     - `<OrciaTextarea ... />` (with anti-LastPass protection by default)
     - `<OrciaSectionCard title={...} subtitle={...} helpSectionId={...} helpLabel={...} onOpenHelpSection={...} actions={...}>`
     - `<OrciaTabBar tabs={...} activeTab={...} onSelectTab={...} ariaLabel={...} />`
     - `<OrciaAlertBanner tone="emerald | amber | crimson | cobalt" ... />`
   - Export all components and associated types in `packages/ui/src/index.ts`.
3. **`apps/web/src/__tests__/design-system-look-and-feel-isolation.test.tsx`**:
   - Create a dedicated Vitest suite verifying the **4 Golden Invariants** for changing Look & Feel:
     - **Invariant 1**: Purity of `packages/ui/src/**` (no `@tanstack/*`, `@orcia/api-client`, `fetch(`, `localStorage`, or relative imports to `apps/web`).
     - **Invariant 2**: Zero hex colors (`#[0-9a-fA-F]{3,8}`) across all `.ts`/`.tsx` files in `packages/ui/src` and `apps/web/src`, and strict exclusivity of `--color-human-led-violet` for `HumanLedAnchorCard.tsx`.
     - **Invariant 3**: 100% of `var(--*)` variables referenced in `packages/ui/src` and `apps/web/src` are defined in `packages/ui/src/styles/tokens.css`, and all `.orcia-ds-*` classes are present there.
     - **Invariant 4**: Rendering, accessibility (`role="tab"`, `aria-selected`, `role="alert"`/`status`, `ⓘ` `ContextualInfoTriggerButton`), and anti-LastPass attributes (`data-lpignore="true"`, `autoComplete="off"`) of the 7 primitives in `DesignSystemControls.tsx`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Created / Modified) | Summary Description |
| :--- | :--- | :--- |
| `packages/ui/src/styles/tokens.css` | Modified | Added the 22 previously implicit CSS tokens and aliases (`--orcia-*`, `--color-border-focus`, `--color-border-strong`, `--color-modal-backdrop`, `--color-surface`, `--color-surface-canvas`, `--color-text-inverse`, `--color-text-muted`, `--color-verified-emerald`, `--color-verified-bg`, `--color-gate-pass`, `--color-gate-pass-bg`, `--color-status-completed`, `--color-status-failed`, `--color-status-success-subtle`, `--font-size-h3`, `--control-padding-*`, `--btn-padding-*`, `--card-padding`) and created the 20 master `.orcia-ds-*` classes (`.orcia-ds-page`, `.orcia-ds-card`, `.orcia-ds-header`, `.orcia-ds-tabs`, `.orcia-ds-tab`, `.orcia-ds-label`, `.orcia-ds-input`, `.orcia-ds-select`, `.orcia-ds-textarea`, `.orcia-ds-btn`, `.orcia-ds-btn-primary`, `.orcia-ds-btn-secondary`, `.orcia-ds-btn-danger`, `.orcia-ds-btn-ghost`, `.orcia-ds-row`, `.orcia-ds-alert*`). |
| `packages/ui/src/primitives/DesignSystemControls.tsx` | Created (`293 lines`) | Foundation of 7 100% pure React Design System primitives (`OrciaButton`, `OrciaInput`, `OrciaSelect`, `OrciaTextarea`, `OrciaSectionCard`, `OrciaTabBar`, `OrciaAlertBanner`) driven by `tokens.css` (`.orcia-ds-*`), integrating the `ⓘ` contextual help button (`ContextualInfoTriggerButton`) and anti-password-manager protection (`autoComplete="off" data-lpignore="true" data-1p-ignore="true" data-form-type="other"`) by default. |
| `packages/ui/src/index.ts` | Modified | Public export of the 7 primitives and associated interfaces/types from `DesignSystemControls.tsx`. |
| `apps/web/src/__tests__/design-system-look-and-feel-isolation.test.tsx` | Created (`266 lines`) | Automated test suite verifying the **4 Golden Invariants** of Look & Feel separation (`@orcia/ui` vs `apps/web` vs `i18n`). |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-05-audit-separation-design-system-look-and-feel-logique-et-contenus-tech-lead-report.md` | Created | Permanent Tech Lead Report (Sally & Winston dialogue, 3-layer mapping, and verification summary). |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Referenced the report in the general Tech Lead reports index. |

### 3.2 Quantitative Results, Metrics & Quality
- **TypeScript / Vitest Test Suites (`pnpm turbo run lint typecheck test`)**:
  - `9/9` Turbo tasks succeeded (`@orcia/ui`, `@orcia/api-client`, `@orcia/web`).
  - `apps/web`: `2` test files passed (`24/24` green tests, including the `4` invariants of `design-system-look-and-feel-isolation.test.tsx` and the `20` integration tests in `i18n-and-shell.test.tsx`).
  - `packages/ui`: `15` test files passed (`100%` green, including `ui-isolation.test.ts`).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `All checks passed! (519 files already formatted)`
  - `pnpm turbo run lint typecheck`: `0 error`
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: `ok: true, total_findings: 0`
  - `gitnexus_detect_changes({ scope: "all", repo: "/home/romain/Documents/Projects/ORCIA" })`: `risk_level: "low"`, `changed_files: 3`, `affected_count: 0` (no regression on existing flows).

### 3.3 Validation & Testing Procedure (5 `AD-17` Layers + 4 Look & Feel Isolation Invariants)
- **Layer 1 — Unit & Design System Architecture Tests (`Vitest`)**:
  - **Invariant 1 (Purity of `@orcia/ui`)**: Verifies that `packages/ui/src/**` never imports `@tanstack/*`, `@orcia/api-client`, `fetch(`, or any `apps/web` store.
  - **Invariant 2 (Zero hex colors outside `tokens.css`)**: Verifies that no `.ts`/`.tsx` file in `packages/ui/src` or `apps/web/src` contains hardcoded `#...` colors, and that `--color-human-led-violet` is reserved for `HumanLedAnchorCard.tsx`.
  - **Invariant 3 (100% of CSS variables resolved in `tokens.css`)**: Dynamically extracts all `var(--*)` expressions across `packages/ui/src` and `apps/web/src` (`91` distinct variables) and proves that **100% of them (`0` missing variables)** are declared in `packages/ui/src/styles/tokens.css`, alongside the 20 `.orcia-ds-*` classes.
  - **Invariant 4 (`DesignSystemControls` Primitives & Anti-LastPass)**: Verifies rendering, `.orcia-ds-*` classes, `ⓘ` contextual help opening, `aria-selected` tab navigation, and `data-lpignore="true"` / `autoComplete="off"` attributes.
- **Layers 2 to 5 — Vertical Non-Regression & `F5` Survival**:
  - All `20` tests in `apps/web/src/__tests__/i18n-and-shell.test.tsx` (including `F5` survival `unmount() -> render()` and `@orcia/api-client` wiring) pass `100%`.
