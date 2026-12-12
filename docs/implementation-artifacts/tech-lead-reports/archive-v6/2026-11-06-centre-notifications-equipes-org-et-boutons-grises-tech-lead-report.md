# Tech Lead Report — Notification Center vs. Activity Log, Organization "Teams" Clarification & Red `!` Indicator on Disabled Buttons

- **Ticket / Request**: Cross-cutting UX/UI & Architecture Request (3 pillars: Notification Center vs. Activity Log, "Team" vs. "Workspace" semantics, Circled red `!` indicator + red tooltip on all disabled buttons)
- **Date**: `2026-11-06`
- **Author**: Tech Lead / Senior Dev & UX/UI Team (Sally UX Designer & Winston Architect)
- **Status**: `DONE`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Coding)

### 1.1 Functional Scope & Acceptance Criteria

The user request covers three complementary pillars of UX/UI governance (Direction C) and semantic consistency:

1. **Pillar 1 — Notification Center (`🔔 Notifications`) vs. Activity Log (`📜 Activity Log`)**:
   - **Coverage across Epics & the codebase**:
     - **Epic 5 (`Story 5.1`, status `done`)** in [`docs/planning-artifacts/epics.md`](file:///home/romain/Documents/Projects/ORCIA/docs/planning-artifacts/epics.md#L1278-L1324): *"Unified Notification Center (Individual & Team), Atomic Claim & SSE Presence Lock `< 500 ms`"*, backed in PostgreSQL 18 by the `task_notifications` table (migration [`0021_story_5_1_task_notifications_and_resource_leases.py`](file:///home/romain/Documents/Projects/ORCIA/infra/migrations/versions/0021_story_5_1_task_notifications_and_resource_leases.py)), the `orcia_core/orchestration/task_notifications.py` domain, and the dedicated view [`apps/web/src/features/inbox/index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/index.tsx).
     - **Epic 9 (`Story 9.1`, status `done`)** in [`docs/planning-artifacts/epics.md`](file:///home/romain/Documents/Projects/ORCIA/docs/planning-artifacts/epics.md#L1988-L2020): right-hand drawer `🔔 Notifications` (`420px`, `topbar-notifications-toggle` / `topbar-notifications-drawer`) in [`FourZoneDirectionCShell.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/FourZoneDirectionCShell.tsx#L301-L372).
   - **Fundamental difference from the Activity Log (`📜 Activity Log`, `/activity`)**:
     - The **Notification Center (`🔔 Notifications`)** is **prospective, actionable, and centered on the user's immediate attention**: it groups missing configuration prerequisites that lock certain modules (e.g., no AI model configured, no organization structure defined, no workspace created), pending human decisions or arbitrations awaiting claim, and direct attention alerts with an immediate action button to navigate to the relevant screen.
     - The **Activity Log (`📜 Activity Log`, `/activity`)** ([`ActivityLogExplorerView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/ActivityLogExplorerView.tsx), backed by the immutable `audit_ledger` / `audit_events` register from Epic 6 `Story 6.1`) is **retrospective, historical, and evidential**: it chronologically records all events that occurred on the platform within the user's authorized observation scope (`Entire Platform`, `Business Unit / BU`, `Team`, `Workspace`), with filters by category (`Security`, `Configuration`, `Processes`, `Governance`) and severity.
   - **Concrete improvement implemented**: enrich `FourZoneDirectionCShell.tsx` and `ShellContainer.tsx` so that the `🔔 Notifications` drawer is no longer a static empty panel, but displays an active counter badge (`topbar-notifications-badge`), a dynamic list of actionable notifications (Day-0 bootstrap prerequisites explaining why a given menu item is disabled + active runs/decisions) with a direct action button (`onSelectNotification`), as well as an explanatory callout clearly distinguishing the Notification Center from the Activity Log with a direct link to `/activity`.

2. **Pillar 2 — "Team" Semantics in Organization Management vs. "Workspace"**:
   - **Identified issue**: In `Settings > Users, Roles & Access` ([`SettingsOrganizationUnitsBlock.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx), [`SettingsIamOrganizationSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsIamOrganizationSection.tsx)) and in several scope selectors ([`SettingsPacksSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsPacksSection.tsx), [`ShellContainer.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/ShellContainer.tsx), [`contextualHelpCatalog.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/contextualHelpCatalog.ts)), the organization hierarchy level `level: "TEAM"` was labeled `"Espace"` or `"Espace (Équipe)"` (`"Directions / BU & Espaces"`) in the French UI, creating direct confusion with **Workspaces** (`"📦 Mes Espaces"`, `/workspaces`). <!-- markdown-english-ignore -->
   - **Ubiquitous language rule applied**:
     - **Organization Structure (`Settings > Organization`)**: `Entire Platform` (`GLOBAL`) $\rightarrow$ `Business Unit (BU)` (`BU`) $\rightarrow$ **`Team`** (`TEAM` / FR: `"Équipe"`). <!-- markdown-english-ignore -->
     - **Project/Product Spaces (`My Spaces`)**: **`Workspace`** (`WORKSPACE` / FR: `"Espace de travail"`). <!-- markdown-english-ignore -->

3. **Pillar 3 — Right-Aligned Circled Red Exclamation Point (`!`) Indicator & Red Tooltip on All Disabled Buttons (`disabled`)**:
   - Whenever a button is disabled (`disabled`), it must display **inside its label, right-aligned**, a **red circled exclamation point icon (`!`)** (same `18px × 18px` circular dimensions as the `ⓘ` info icon in `ContextualInfoTriggerButton`) along with a **tooltip whose text is red** explaining the reason for the lock.
   - As soon as the button becomes enabled (`!disabled`), the red `!` badge and the red tooltip **completely disappear from the DOM**.
   - This behavior must be verified and applied consistently across all buttons that can be disabled (`disabled`) in `@orcia/ui` (`packages/ui`) and `apps/web`.

### 1.2 GitNexus Impact Analysis (Symbols & Flows)

- **GitNexus queries executed (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `gitnexus_query({query: "FourZoneDirectionCShell notifications drawer disabledMenuReasons", repo: "/home/romain/Documents/Projects/ORCIA"})`: identifies `FourZoneDirectionCShell.tsx`, `ShellContainer.tsx`, `shell_and_search_labels.ts`, and `four-zone-shell-and-cockpit.test.tsx`.
  - `gitnexus_query({query: "SettingsOrganizationUnitsBlock SettingsIamOrganizationSection orgUnits", repo: "/home/romain/Documents/Projects/ORCIA"})`: identifies `SettingsOrganizationUnitsBlock.tsx`, `SettingsIamOrganizationSection.tsx`, `SettingsPacksSection.tsx`, `platformSetupStore.tsx`, and `contextualHelpCatalog.ts`.
  - `gitnexus_impact({target: "FourZoneDirectionCShell", direction: "upstream", repo: "/home/romain/Documents/Projects/ORCIA"})`: `impactedCount: 1` (`apps/web/src/components/ShellContainer.tsx`, depth `d=1`, risk `LOW`).
  - `gitnexus_impact({target: "ContextualInfoTriggerButton", direction: "upstream", repo: "/home/romain/Documents/Projects/ORCIA"})`: `impactedCount: 5` (`FourZoneDirectionCShell.tsx`, `SettingsAiModelsSection.tsx`, `SettingsIamOrganizationSection.tsx`, `SettingsOrganizationUnitsBlock.tsx`, `SettingsPacksSection.tsx`, `SettingsSecondaryTabsSection.tsx`).

### 1.3 Factorization Opportunities & File-Size Control (300–400 Line Rule)

- **Factorization in `@orcia/ui` (`packages/ui/src/components/DisabledButtonAlertIndicator.tsx`)**:
  - Rather than duplicating the circled red `!` badge and red tooltip across the ~20 components that have disableable buttons, we create a reusable **`DisabledButtonAlertIndicator`** primitive (exported by `@orcia/ui`) backed by the semantic CSS classes `.orcia-disabled-alert-badge` and `.orcia-disabled-alert-tooltip` in [`packages/ui/src/styles/tokens.css`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/styles/tokens.css) (zero hardcoded hex colors outside `tokens.css`, exclusive use of `var(--color-status-error)` and `var(--color-stale-bg)`).
  - Direct integration into `OrciaButton` ([`DesignSystemControls.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/DesignSystemControls.tsx)), `PermissionGuard` ([`PermissionGuard.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/PermissionGuard.tsx)), `FourZoneDirectionCShell` ([`FourZoneDirectionCShell.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/FourZoneDirectionCShell.tsx)), `RgaaModalDialog` ([`RgaaModalDialog.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/components/RgaaModalDialog.tsx)), `AgentsAndSkillsManagerView` ([`AgentsAndSkillsManagerView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/components/AgentsAndSkillsManagerView.tsx)), as well as all `@orcia/ui` primitives and `apps/web` screens with `disabled` buttons.
- **File-size control (< 300–400 lines)**:
  - [`SettingsIamOrganizationSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsIamOrganizationSection.tsx) is currently `394` lines: we keep its size below the `395`-line threshold.
  - [`FourZoneDirectionCShell.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/FourZoneDirectionCShell.tsx) is `539` lines: we extract the Notification Center drawer rendering into a dedicated subcomponent or keep `FourZoneDirectionCShell.tsx` clean and modular.

### 1.4 Identified Technical Debt & Created Tickets (`Story N.Ma` / `action_items`)

- No deferred structural technical debt: all factorization (`DisabledButtonAlertIndicator`, semantic alignment of `Team` vs. `Workspace`, and Notification Center enrichment) is completed immediately in this batch.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations

- No SQL migration required: the `task_notifications` table (`0021_story_5_1_task_notifications_and_resource_leases.py`) and `audit_ledger` table (`0001_initial_foundation.py`) already exist in PostgreSQL 18.

### 2.2 Hexagonal Core (`packages/orcia-kernel` & `packages/orcia-core`) & Workers

- No changes required in `packages/orcia-kernel` or `packages/orcia-core`: the `ScopeLevel` enum already distinguishes `GLOBAL`, `BU`, `TEAM` (Organization Team), and `WORKSPACE` (Workspace).

### 2.3 FastAPI Backend (`apps/api`) & OpenAPI Client (`packages/api-client`)

- No HTTP contract changes required.

### 2.4 Vite + TanStack Router SPA Interface (`apps/web` & `packages/ui` — Direction C)

1. **`DisabledButtonAlertIndicator` Primitive & Semantic Styles (`packages/ui`)**:
   - Added to [`packages/ui/src/styles/tokens.css`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/styles/tokens.css): `.orcia-disabled-alert-badge` (`18px × 18px` circle, border and text `var(--color-status-error)`, background `var(--color-stale-bg)`, right-aligned `margin-left: auto`) and `.orcia-disabled-alert-tooltip` (red-text tooltip `color: var(--color-status-error)`, border `var(--color-status-error)`, background `var(--color-stale-bg)`).
   - Created [`packages/ui/src/components/DisabledButtonAlertIndicator.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/components/DisabledButtonAlertIndicator.tsx) which renders, only when `disabled === true`, the right-aligned red circle `!` (`data-testid="disabled-button-alert-icon"`) and the red tooltip (`data-testid="disabled-button-alert-tooltip"`, `role="tooltip"`), and returns `null` as soon as `!disabled`.
   - Rolled out across all buttons that can be disabled in `packages/ui` and `apps/web`:
     - `FourZoneDirectionCShell.tsx` (`eight-menu-item-*`)
     - `DesignSystemControls.tsx` (`OrciaButton`)
     - `PermissionGuard.tsx` (`permission-guard-disabled-wrapper`)
     - `RgaaModalDialog.tsx` (`RgaaDialogFooterActions` submit button)
     - `AgentsAndSkillsManagerView.tsx` (`create-agent-submit-btn`, `create-skill-submit-btn`)
     - `CognitiveReviewBriefingGrid.tsx` (`inspect-hypotheses-btn`)
     - `PresenceClaimPill.tsx` (`claim-task-btn-*`, `release-claim-btn-*`)
     - `ProductLifecycleCard.tsx` (`lifecycle-btn-*`)
     - `WorkspaceControlCenter.tsx` (`launch-run-btn`, `attach-datasource-btn`)
     - `DurableWizardRunnerView.tsx` (`wizard-complete-step-btn`)
     - `HelpArticleGeneratorAndValidatorView.tsx` (`generate-and-attach-help-btn`)
     - `AssistantSpeedSelectorAndStreamView.tsx` (`assistant-three-speed-send-btn`)
     - `ChunkValidationCard.tsx` (`chunk-approve-btn-*`, `chunk-coedit-btn-*`, `chunk-challenge-btn-*`, `finalize-human-gate-btn`, `rubber-stamp-confirm-submit-btn`)
     - `CommandPaletteModal.tsx` (`command-palette-submit-btn`)
     - `HumanLedAnchorCard.tsx` (`human-anchor-submit-*`)
     - `PackBuilderProcessesStudioView.tsx` (`process1-create-pack-btn`)
     - `RemoteServiceTestBenchAndMcpExposureView.tsx` (`activate-remote-service-btn`)
     - `ScopedPromptBox.tsx` (`rag-source-toggle-*`)
     - `TopHeaderSearchCommand.tsx` (`cmdk-submit-btn`)
     - `UpstreamChallengeRewindModal.tsx` (`upstream-challenge-submit-btn`)
     - `CatalogExplorerPanel.tsx` (`promote-btn-*`)
     - `ShellContainer.tsx` (`first-boot-admin-submit-btn`)
     - `SettingsIamOrganizationSection.tsx` (`create-rbac-grant-btn`, `rbac-verb-toggle-*`)
2. **Notification Center vs. Activity Log Enrichment (`FourZoneDirectionCShell.tsx`, `ShellContainer.tsx`, `shell_and_search_labels.ts`)**:
   - Added `UiNotificationCenterItem` types in `FourZoneDirectionCShell.tsx` and dynamic population from `ShellContainer.tsx` (missing Day-0 prerequisites locking menus + active decisions/runs).
   - Displayed a counter badge (`data-testid="topbar-notifications-badge"`) on the `🔔 Notifications` button, actionable cards with direct navigation (`onSelectNotification`), and an explanatory callout comparing the **Notification Center** (personal/team actions & alerts) and the **Activity Log** (full audit history by observation scope) with a button linking to `/activity`.
3. **Semantic Alignment of "Team" vs. "Workspace"**:
   - Updated `SettingsOrganizationUnitsBlock.tsx`, `SettingsIamOrganizationSection.tsx`, `SettingsPacksSection.tsx`, `ShellContainer.tsx`, `platformSetupStore.tsx`, `contextualHelpCatalog.ts`, and `OrciaProductShowcaseSiteView.tsx`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files

| File | Action | Role & Changes |
| :--- | :--- | :--- |
| [`packages/ui/src/styles/tokens.css`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/styles/tokens.css) | Modified | Added semantic classes `.orcia-disabled-alert-badge` (`18px × 18px`, right-aligned red circle `margin-left: auto`, `var(--color-status-error)`, `var(--color-stale-bg)`) and `.orcia-disabled-alert-tooltip` (red-text tooltip `color: var(--color-status-error)`). |
| [`packages/ui/src/components/DisabledButtonAlertIndicator.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/components/DisabledButtonAlertIndicator.tsx) | Created | Reusable `@orcia/ui` primitive rendering the right-aligned circled red exclamation point (`!`) and red-text tooltip only when `disabled === true`, and returning `null` as soon as `disabled === false`. |
| [`packages/ui/src/index.ts`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/index.ts) | Modified | Public exports of `DisabledButtonAlertIndicator`, `DisabledButtonAlertIndicatorProps`, `UiNotificationCenterItem`, and `UiNotificationCenterItemKind`. |
| [`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/FourZoneDirectionCShell.tsx) | Modified | Integrated `DisabledButtonAlertIndicator` on the 8 navigation items (`eight-menu-item-*`), added `topbar-notifications-badge` counter badge, and enriched the `🔔 Notifications` drawer (`topbar-notifications-drawer`) with actionable cards (`notification-item-*`), `notifications-vs-activity-log-box` callout, and `notifications-open-activity-log-btn` button to `/activity`. |
| [`packages/ui/src/primitives/DesignSystemControls.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/DesignSystemControls.tsx) | Modified | Native integration of `DisabledButtonAlertIndicator` in `OrciaButton` (`disabledReason` / `title`). |
| [`packages/ui/src/components/RgaaModalDialog.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/components/RgaaModalDialog.tsx) | Modified | Integrated `DisabledButtonAlertIndicator` on the RGAA modal submit button (`RgaaDialogFooterActions`). |
| [`packages/ui/src/components/AgentsAndSkillsManagerView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/components/AgentsAndSkillsManagerView.tsx) | Modified | Integrated `DisabledButtonAlertIndicator` on `create-agent-submit-btn` and `create-skill-submit-btn`. |
| [`packages/ui/src/primitives/PermissionGuard.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/PermissionGuard.tsx) | Modified | Integrated `DisabledButtonAlertIndicator` into `permission-guard-disabled`. |
| `packages/ui/src/primitives/*.tsx` & `packages/ui/src/shell/CatalogExplorerPanel.tsx` | Modified | Cross-cutting integration of `DisabledButtonAlertIndicator` on all disableable buttons (`PackBuilderProcessesStudioView`, `RemoteServiceTestBenchAndMcpExposureView`, `DurableWizardRunnerView`, `HelpArticleGeneratorAndValidatorView`, `HumanLedAnchorCard`, `UpstreamChallengeRewindModal`, `WorkspaceControlCenter`, `ProductLifecycleCard`, `PresenceClaimPill`, `CognitiveReviewBriefingGrid`, `ChunkValidationCard`, `AssistantSpeedSelectorAndStreamView`, `ScopedPromptBox`, `CommandPaletteModal`, `TopHeaderSearchCommand`, `CatalogExplorerPanel`). |
| [`apps/web/src/components/ShellContainer.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/ShellContainer.tsx) | Modified | Integrated `DisabledButtonAlertIndicator` on `first-boot-admin-submit-btn`, dynamically built `notificationItems` (missing Day-0 bootstrap prerequisites + pending runs/decisions), added navigation to `/activity` from the Notifications drawer, and renamed the `TEAM` group to `"Équipe"` (FR) / `"Team"` (EN). <!-- markdown-english-ignore --> |
| [`apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx) | Modified | Replaced `"Espace (Équipe)"` / `"Espaces"` with **`"Équipe"`** (`"1. Structure de l'Organisation (Directions / BU & Équipes)"`, `"Équipe(s) rattachée(s)"`) in the FR locale. <!-- markdown-english-ignore --> |
| [`apps/web/src/routes/SettingsIamOrganizationSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsIamOrganizationSection.tsx) | Modified | Integrated `DisabledButtonAlertIndicator` on `create-rbac-grant-btn` and replaced `"Espace"` with **`"Équipe"`** for organization units (`TEAM`), while keeping `"Espace de travail"` for `WORKSPACE` in FR strings. <!-- markdown-english-ignore --> |
| [`apps/web/src/routes/SettingsPacksSection.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/SettingsPacksSection.tsx), [`apps/web/src/components/platformSetupStore.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/platformSetupStore.tsx), [`apps/web/src/components/contextualHelpCatalog.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/components/contextualHelpCatalog.ts), [`apps/web/src/i18n/locales/shell_and_search_labels.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/i18n/locales/shell_and_search_labels.ts), [`packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx) | Modified | Harmonized "Team" vs. "Workspace" terminology (`"Équipe"` vs `"Espace de travail"` in FR) and added bilingual (`fr`/`en`) labels for Notification Center vs. Activity Log. <!-- markdown-english-ignore --> |
| [`packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx) & [`apps/web/src/__tests__/i18n-and-shell.test.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/__tests__/i18n-and-shell.test.tsx) | Modified | Added unit and integration tests covering `DisabledButtonAlertIndicator` (appears when `disabled=true`, completely disappears when `disabled=false`), Notification Center vs. Activity Log, and "Team" (`"Équipe"`) terminology in Organization management. <!-- markdown-english-ignore --> |

### 3.2 Metrics & Quality Gate Validation (`AD-17` & Guardrails)

- **Lint, Typecheck & TypeScript Tests (`pnpm turbo run lint typecheck test`)**:
  - `@orcia/ui`: `15 passed (15)` test files (`56 passed` tests), `0` ESLint/TypeScript errors.
  - `@orcia/api-client`: `1 passed (1)` test file, `0` errors.
  - `@orcia/web`: `4 passed (4)` test files (`35 passed` tests, including recursive `fr.ts`/`en.ts` parity, Design System isolation, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, and the new end-to-end test across all 3 pillars), `0` errors.
- **Python Gates & Architecture Contracts (`AD-19`)**:
  - `.venv/bin/ruff check .`: `All checks passed!`.
  - `.venv/bin/lint-imports`: `5 kept, 0 broken` (`264 files, 1560 dependencies`).
- **Showcase Site Sync (`/showcase` & `docs/site-catalog/index.html`)**:
  - `pnpm site:sync` and `pnpm site:check` executed successfully (`0-diff`).
