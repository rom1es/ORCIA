# 2026-11-08 — Audit & Refactoring of UI Icon Centralization (`@orcia/ui` & `apps/web`)

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-centralisation-icones-ui` (`Cross-Cutting Adjustment — @orcia/ui Design System & Direction C SPA`)
- **Author / Context**: Comprehensive audit and full refactoring of icon management across the `@orcia/ui` Design System (`packages/ui/src/`) and the web application (`apps/web/src/`). Established a single source of truth (`packages/ui/src/components/icons/`) ensuring that any icon change in the central registry propagates immediately across all consuming components and screens (`UX-DR1` through `UX-DR16`, `DESIGN.md`, `AD-19`).
- **Associated Commits**: `pending`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Identified issue**:
  - During the exhaustive audit of `packages/ui/src/` and `apps/web/src/`, **zero orphan inline `<svg>` elements** were detected (`0` occurrences of `<svg>`), yet **no central icon registry existed** in `@orcia/ui`.
  - All UI icons (navigation menus, workspace/scope switchers, Assistant action buttons, status indicators, accordion chevrons, modal/drawer close buttons, contextual help triggers `ⓘ`, and alert badges `!`) were scattered as hardcoded Unicode glyphs or isolated local dictionaries across more than 25 files (`DEFAULT_EIGHT_FIXED_MENU_ENTRIES` in `FourZoneDirectionCShell.tsx`, `MODULE_ICONS` in `GlobalSidebar.tsx`, `LEVEL_ICONS` in `ScopeSwitcher.tsx`, action buttons in `AssistantResponseFooterActionsAndCitations.tsx`, `AssistantSpeedSelectorAndStreamView.tsx`, `ContextualInfoTriggerButton.tsx`, `DisabledButtonAlertIndicator.tsx`, etc.).
- **Expected behavior vs current behavior**:
  - **Current**: Changing an icon for a module (e.g., `processes`, `cockpit`, `configuration`), an action (e.g., `copy`, `regenerate`, `send`, `stop`, `close`), or a chevron requires manually searching and replacing strings scattered across `packages/ui` and `apps/web`, with a high risk of visual inconsistency.
  - **Expected**: Have a **centralized, strongly typed icon registry** (`ORCIA_ICONS`, `OrciaIconName`, `getOrciaIconGlyph`, `<OrciaIcon name="..." />`) in `packages/ui/src/components/icons/` exported by `@orcia/ui`. Every icon displayed in the UI comes from this single registry: **if an icon's definition is changed in this central registry, the change is immediately reflected in every UI where it is used**.
- **Specific `ARCHITECTURE-SPINE.md` & `DESIGN.md` constraints**:
  - Strict isolation of `packages/ui`: zero imports from `@tanstack/react-router`, `@orcia/api-client`, `zustand`, or `apps/web` stores.
  - Zero hardcoded hex colors outside `packages/ui/src/styles/tokens.css`, and exclusive reservation of `--color-human-led-violet` for `HumanLedAnchorCard.tsx`.
  - RGAA 4.1 accessibility: `aria-hidden="true"` by default on decorative icons, or `role="img"` + `aria-label` when `ariaLabel` is provided.
  - Compliance with the file size threshold (`300–400` lines maximum per created file).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `gitnexus_query({search_query: "icon glyph badge button rail header modal", repo: "/home/romain/Documents/Projects/ORCIA"})`: identified the structural components of the Direction C Shell and interaction primitives.
  - `gitnexus_context({name: "FourZoneDirectionCShell", file_path: "packages/ui/src/primitives/FourZoneDirectionCShell.tsx"})`: called by `InnerShellContainer` (`apps/web/src/components/ShellContainer.tsx`) and tested in `four-zone-shell-and-cockpit.test.tsx` and `i18n-and-shell.test.tsx`.
  - `gitnexus_impact({target: "ContextualInfoTriggerButton", direction: "upstream"})` and `gitnexus_impact({target: "DisabledButtonAlertIndicator", direction: "upstream"})`: `DisabledButtonAlertIndicator` impacts `42` upstream symbols (`24` direct callers via `OrciaButton`, `FourZoneDirectionCShell`, `RgaaModalDialog`, etc. — `HIGH` risk level), requiring `100 %` preservation of `data-testid` attributes and DOM structure.
- **Exploration & Key Figures (Exhaustive Codebase Audit)**:
  - **Inline SVG (`<svg ...>`)**: `0` occurrences in `packages/ui/src/` and `apps/web/src/`.
  - **Redundant local icon dictionaries identified**:
    1. `DEFAULT_EIGHT_FIXED_MENU_ENTRIES` in `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` (`◈`, `💬`, `☍`, `🤖`, `📦`, `📊`, `⚙`, `❓`, plus `📜` and `📖`).
    2. `MODULE_ICONS` in `packages/ui/src/shell/GlobalSidebar.tsx` (`🏠`, `🔔`, `📦`, `🧬`, `🛡️`, `📊`, `⚙️`, `🚀`, and `❖`).
    3. `LEVEL_ICONS` in `packages/ui/src/shell/ScopeSwitcher.tsx` (`🌐`, `🏢`, `👥`, `🗂️`).
    4. `DEFAULT_MODULES` in `apps/web/src/components/shellPresets.ts` (icon names not resolved through a central registry).
  - **UI components with hardcoded icons identified**:
    - `ContextualInfoTriggerButton.tsx` (`i` / `ⓘ`), `DisabledButtonAlertIndicator.tsx` (`!`), `RgaaModalDialog.tsx` (`✕`, `⚠️`), `FormattedMarkdownContent.tsx` (`✓`).
    - `AssistantResponseFooterActionsAndCitations.tsx` (`👍`, `👎`, `📋`, `✓`, `↻`, `📄`, `☍`, `⋯`, `💻`, `🗂️`, `↗`), `AssistantSpeedSelectorAndStreamView.tsx` (`▶`, `■`, `⏹`, `▾`, `↓`, `📁`, `📌`, `+`, `×`), `AssistantThinkingSubWindow.tsx` (`⌄`, `›`, `⏳`, `✓`), `AssistantPromptPlusAndAutocomplete.tsx` (`💻`, `🗂️`, `▸`, `📄`, `📁`, `🤖`, `🛠️`), `AssistantModelAndEffortPopover.tsx` (`✓`, `🧠`, `▸`).
    - `TopHeaderBar.tsx` (`🗂️`, `🎯`, `🟢`, `🔴`, `🟡`), `TopHeaderSearchCommand.tsx` (`✨`, `❓`, `🎯`), `UserAccountDropdownAndSettingsModal.tsx` (`👤`, `☀️`, `🌙`), `UserSettingsModalTabs.tsx` (`❓`, `🔔`, `✅`), `CollapsibleAppRail.tsx` (`🔔`, `🟢`), `ContextualHelpColumnAndCenter.tsx` (`ⓘ`, `❓`, `▾`, `▸`), `BiModeLoginView.tsx` (`🔐`, `▾`, `▸`), `ChunkValidationCard.tsx` (`✓`, `✍️`, `⏪`, `🛡️`, `⚠️`), `CognitiveReviewBriefingGrid.tsx` (`🛡️`, `✓`, `⚠️`, `⚖️`), `ActivityLogExplorerView.tsx` (`🕒`, `👤`, `📍`), `WorkspaceControlCenter.tsx` (`⚡`, `👁️`), `AppShellTopbar.tsx` (`🔍`, `💬`, `▾`, `🌙`), `OntologyAndKbExplorerPanel.tsx` (`↻`), `AgentStudioCardItem.tsx` & `SkillStudioCardItem.tsx` (`🔒`, `📦`, `👥`, `✓`, `💬`, `⚡`), and `apps/web/src/` views (`ShellContainer.tsx`, `ontology/index.tsx`, `SavedConversationsAndThreadView.tsx`, `WorkspaceStudioCardsAndDetailView.tsx`).
- **Refactoring Opportunities & Elimination of Emerging Technical Debt**:
  - Created central module `packages/ui/src/components/icons/` split into two concise files (`< 220` lines each) to strictly comply with the `300–400` line limit:
    - `packages/ui/src/components/icons/iconRegistry.ts`: typed definitions `OrciaIconName`, `OrciaIconDefinition`, `ORCIA_ICONS`, helpers `getOrciaIconGlyph(name)`, `getOrciaIconDefinition(name)`, and semantic lookup tables (`ORCIA_EIGHT_MENU_ICON_NAMES`, `ORCIA_MODULE_ICON_NAMES`, `ORCIA_SCOPE_LEVEL_ICON_NAMES`).
    - `packages/ui/src/components/icons/OrciaIcon.tsx`: standardized, accessible React component `<OrciaIcon />` (`aria-hidden="true"` by default or `role="img"` + `aria-label` when labeled, `data-orcia-icon={name}` attribute) that reacts to any update in `ORCIA_ICONS`.
    - `packages/ui/src/components/icons/index.ts`: export barrel re-exported in `packages/ui/src/index.ts`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No PostgreSQL 18 schema change required (purely `@orcia/ui` Design System and `apps/web` SPA refactoring).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- Zero impact on `packages/orcia-kernel` or `packages/orcia-core` (`AD-19` modular boundaries intact).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Zero impact on OpenAPI 3.1 schemas or `@orcia/api-client` (`0-diff` preserved).

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
1. **Creation of the Central Icon Registry (`packages/ui/src/components/icons/`)**:
   - Define `ORCIA_ICONS` as the single source of truth mapping each semantic `OrciaIconName` key (e.g., `cockpit`, `assistant`, `processes`, `agents`, `spaces`, `finops`, `activity`, `configuration`, `help`, `vocabulary`, `search`, `notifications`, `user`, `close`, `check`, `cross`, `warning`, `alertBadge`, `infoBadge`, `chevronDown`, `chevronRight`, `caretDown`, `caretRight`, `play`, `playOutline`, `stopSquare`, `stopButton`, `regenerate`, `rollback`, `rewind`, `copy`, `like`, `dislike`, `moreHorizontal`, `externalLink`, `arrowDown`, `arrowUp`, `hourglass`, `folder`, `pin`, `laptop`, `workspaceFolder`, `document`, `globe`, `organizationBu`, `team`, `lock`, `pack`, `tools`, `brain`, `sparkles`, `target`, `lightning`, `shield`, `scale`, `pen`, `eye`, `clock`, `locationPin`, `sun`, `moon`, `plug`, `compass`, `desktop`, `dna`, `rocket`, `home`, `brandLogo`, `statusHealthy`, `statusWarning`, `statusError`, `plus`, `minus`, `money`, `book`, `books`, `keyLock`, `star`) to its definition (`glyph`, `category`, `description`).
   - Create `<OrciaIcon name="..." />` reading `ORCIA_ICONS[name].glyph` dynamically and applying `data-orcia-icon={name}` as well as RGAA accessibility attributes.
   - Export `ORCIA_ICONS`, `OrciaIcon`, `getOrciaIconGlyph`, `getOrciaIconDefinition`, `ORCIA_EIGHT_MENU_ICON_NAMES`, `ORCIA_MODULE_ICON_NAMES`, `ORCIA_SCOPE_LEVEL_ICON_NAMES`, and their types from `packages/ui/src/index.ts`.
2. **Refactoring of `@orcia/ui` and `apps/web` Components to the Central Registry**:
   - Replace hardcoded icon dictionaries and scattered UI glyphs in `FourZoneDirectionCShell.tsx`, `GlobalSidebar.tsx`, `ScopeSwitcher.tsx`, `AppShellTopbar.tsx`, `TopHeaderBar.tsx`, `TopHeaderSearchCommand.tsx`, `CollapsibleAppRail.tsx`, `ContextualInfoTriggerButton.tsx`, `DisabledButtonAlertIndicator.tsx`, `RgaaModalDialog.tsx`, `FormattedMarkdownContent.tsx`, `ContextualHelpColumnAndCenter.tsx`, `AssistantSpeedSelectorAndStreamView.tsx`, `AssistantResponseFooterActionsAndCitations.tsx`, `AssistantThinkingSubWindow.tsx`, `AssistantPromptPlusAndAutocomplete.tsx`, `AssistantModelAndEffortPopover.tsx`, `AssistantFoldersAndCollaborativeThreadView.tsx`, `AssistantGovernanceModalAndStudio.tsx`, `AssistantGovernanceModeATabs.tsx`, `AssistantGovernanceStudioModeB.tsx`, `AgentStudioCardItem.tsx`, `SkillStudioCardItem.tsx`, `BiModeLoginView.tsx`, `ChunkValidationCard.tsx`, `CognitiveReviewBriefingGrid.tsx`, `ActivityLogExplorerView.tsx`, `WorkspaceControlCenter.tsx`, `UserAccountDropdownAndSettingsModal.tsx`, `UserSettingsModalTabs.tsx`, `OntologyAndKbExplorerPanel.tsx`, `GuidanceDrawer.tsx`, `HelpArticleGeneratorAndValidatorView.tsx`, `MobileCompanionView.tsx`, `ProgressiveDay0AccostageBanner.tsx`, `ScopedPromptBox.tsx`, `SprintContextWidget.tsx`, `UpstreamChallengeRewindModal.tsx`, as well as in `apps/web/src/components/ShellContainer.tsx`, `apps/web/src/components/shellPresets.ts`, `apps/web/src/features/ontology/index.tsx`, `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx`, and `apps/web/src/features/workspaces/WorkspaceStudioCardsAndDetailView.tsx`.
3. **Automated Anti-Regression Audit Tests (Vitest)**:
   - Create `packages/ui/src/__tests__/icon-registry-centralization.test.tsx` verifying:
     1. Zero orphan inline `<svg` elements exist in `packages/ui/src/` or `apps/web/src/` outside the central `packages/ui/src/components/icons/` module.
     2. Zero local icon dictionaries detached from `ORCIA_ICONS` exist in shell/primitive components.
     3. Any change to a definition in `ORCIA_ICONS` (e.g., temporarily replacing a glyph in the central registry) is **immediately reflected** in the rendered DOM of `<OrciaIcon />`, `FourZoneDirectionCShell`, `GlobalSidebar`, `ScopeSwitcher`, `AssistantResponseFooterActionsAndCitations`, `AssistantSpeedSelectorAndStreamView`, `ContextualInfoTriggerButton`, `DisabledButtonAlertIndicator`, etc.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed & Modified Files

| File | Action | Role & Changes |
| :--- | :--- | :--- |
| `packages/ui/src/components/icons/iconRegistry.ts` | **Created** (`245` lines) | Single source of truth (`ORCIA_ICONS`) centralizing `97` typed `OrciaIconName` keys by category (`navigation`, `action`, `status`, `chevron`, `scope`, `assistant`, `governance`), accessors `getOrciaIconDefinition(name)` / `getOrciaIconGlyph(name)`, and lookup tables (`ORCIA_EIGHT_MENU_ICON_NAMES`, `ORCIA_MODULE_ICON_NAMES`, `ORCIA_SCOPE_LEVEL_ICON_NAMES`). |
| `packages/ui/src/components/icons/OrciaIcon.tsx` | **Created** (`47` lines) | Standardized React component `<OrciaIcon name="..." />` dynamically reading `getOrciaIconGlyph(name)` with `data-orcia-icon={name}` attribute and RGAA 4.1 accessibility (`aria-hidden="true"` by default or `role="img"` + `aria-label` when `ariaLabel` is supplied). |
| `packages/ui/src/components/icons/index.ts` | **Created** (`16` lines) | Public entry point of the icons module, re-exported in `packages/ui/src/index.ts`. |
| `packages/ui/src/__tests__/icon-registry-centralization.test.tsx` | **Created** (`368` lines) | 5-gate Vitest anti-regression audit suite: (1) zero orphan inline `<svg` outside `components/icons/`, (2) zero disconnected local icon dictionary in the Shell, (2b) zero `<span aria-hidden="true">` with hardcoded icon glyph outside `components/icons/`, (3) completeness and RGAA accessibility of `ORCIA_ICONS` / `<OrciaIcon />`, and (4) proof of immediate end-to-end reactivity when a definition in `ORCIA_ICONS` is modified. |
| `packages/ui/src/components/{ContextualInfoTriggerButton,DisabledButtonAlertIndicator,RgaaModalDialog,FormattedMarkdownContent}.tsx` | **Modified** | Replaced hardcoded glyphs (`i`, `!`, `✕`, `⚠️`, `✓`) with `<OrciaIcon />` and `getOrciaIconGlyph(...)`. |
| `packages/ui/src/shell/{GlobalSidebar,ScopeSwitcher,AppShellTopbar,OntologyAndKbExplorerPanel}.tsx` | **Modified** | Removed local `MODULE_ICONS` and `LEVEL_ICONS` in favor of `ORCIA_MODULE_ICON_NAMES`, `ORCIA_SCOPE_LEVEL_ICON_NAMES`, and `<OrciaIcon />`. |
| `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` | **Modified** | Dynamic getter-based binding (`get icon()`) of `DEFAULT_EIGHT_FIXED_MENU_ENTRIES` onto `ORCIA_EIGHT_MENU_ICON_NAMES` and replacement of TopBar/Sidebar/Notifications icons with `<OrciaIcon />`. |
| `packages/ui/src/primitives/{AssistantSpeedSelectorAndStreamView,AssistantResponseFooterActionsAndCitations,AssistantThinkingSubWindow,AssistantPromptPlusAndAutocomplete,AssistantModelAndEffortPopover,AssistantFoldersAndCollaborativeThreadView,AssistantGovernanceModalAndStudio,AssistantGovernanceModeATabs,AssistantGovernanceStudioModeB}.tsx` | **Modified** | Complete centralization of `💬 Mon Assistant` icons (Play `▶`, Stop `■`, `⏹`, `👍`, `👎`, `📋`, `✓`, `↻`, `📄`, `☍`, `⋯`, `⌄`, `›`, `⏳`, `💻`, `🗂️`, `📁`, `📌`, `🧠`, `🔒`, `↺`, `💡`) via `<OrciaIcon />` and `getOrciaIconGlyph(...)`. |
| `packages/ui/src/primitives/{TopHeaderBar,TopHeaderSearchCommand,CollapsibleAppRail,ContextualHelpColumnAndCenter,UserAccountDropdownAndSettingsModal,UserSettingsModalTabs,BiModeLoginView,ChunkValidationCard,CognitiveReviewBriefingGrid,ActivityLogExplorerView,WorkspaceControlCenter,GuidanceDrawer,HelpArticleGeneratorAndValidatorView,MobileCompanionView,ProgressiveDay0AccostageBanner,ScopedPromptBox,SprintContextWidget,UpstreamChallengeRewindModal,AgentStudioCardItem,SkillStudioCardItem,OrciaProductShowcaseSiteView}.tsx` | **Modified** | Replaced all hardcoded icon glyphs and bound `NINE_SCREENS_GUIDE` in `OrciaProductShowcaseSiteView.tsx` via getters onto `ORCIA_ICONS`. |
| `apps/web/src/components/ShellContainer.tsx`, `apps/web/src/features/ontology/index.tsx`, `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx`, `apps/web/src/features/workspaces/{WorkspaceStudioCardsAndDetailView,WorkspaceDetailTabsPanel,WorkspaceGlossaryAndOntologyTab}.tsx` | **Modified** | Direct consumption of `<OrciaIcon />` and `getOrciaIconGlyph(...)` from `@orcia/ui` in `apps/web` views. |

### 3.2 Quantitative Metrics & Quality Gate Validation

- **Centralized semantic icon keys (`ORCIA_ICONS`)**: `97` typed icons (`OrciaIconName`).
- **Orphan inline `<svg>` occurrences outside `packages/ui/src/components/icons/`**: `0` (verified automatically by `Audit Gate 1`).
- **`<span aria-hidden="true">` occurrences with hardcoded icon glyph outside `packages/ui/src/components/icons/`**: `0` (verified automatically by `Audit Gate 2b`).
- **TypeScript / React test suites (`pnpm turbo run lint typecheck test`)**:
  - `@orcia/ui`: `16/16` Vitest test files passed (`69/69` tests `PASS`, including the 5 gates of `icon-registry-centralization.test.tsx`), `lint` `0` errors, `typecheck` `0` errors.
  - `@orcia/web`: `5/5` Vitest test files passed (`40/40` tests `PASS`, including `design-system-look-and-feel-isolation.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, and `i18n-and-shell.test.tsx`), `lint` `0` errors, `typecheck` `0` errors.
  - `@orcia/api-client`: `lint`, `typecheck`, and `test` `PASS` (`0-diff` preserved).
- **Showcase Site Synchronization (`pnpm site:sync` & `pnpm site:check`)**: `PASS` (`apps/web/src/generated/orciaSiteManifest.ts` and `docs/site-catalog/index.html` synchronized).
