---
title: "Align TopBar Brand Mark Quick Theme Toggle Compact Search Trigger and Help Button"
type: feature
ticket: '4'
created: '2026-12-20'
status: done
baseline_revision: '713d194cc4197f69c01a58eafd808a366a81daa5'  # pragma: allowlist secret
risk: medium
context:
  - packages/ui/src/primitives/FourZoneShellTypes.ts
  - packages/ui/src/primitives/FourZoneTopHeaderSection.tsx
  - packages/ui/src/primitives/FourZoneDirectionCShell.tsx
  - apps/web/src/components/useSidebarAccountSettings.ts
  - apps/web/src/components/ShellUserSettingsModal.tsx
  - apps/web/src/components/ShellContainer.tsx
  - apps/web/src/i18n/locales/shell_and_search_labels_fr.ts
  - apps/web/src/i18n/locales/shell_and_search_labels_en.ts
  - apps/web/e2e/helpers/bilingualI18nHelpers.ts
---

# S1.4 — Align TopBar Brand Mark, Quick Theme Toggle, Compact Search Trigger & Help Button

<frozen-after-approval>

## Intent
Align `FourZoneTopHeaderSection` toward `ORCIA-DS@42855a5` (`TopBar.tsx`) by replacing the literal single-letter brand badge with the `w-7 h-7` SVG `brandLogo` mark, upgrading breadcrumbs to `text-sm`, deduplicating the `⌘K` search trigger label, adding a backend-persisted quick Theme toggle wired to `useSidebarAccountSettings`, upgrading the Help toggle to `OrciaButton` (`compass` icon + `orcia-ds-btn-cobalt-outline` active state), and using the `menu` mobile icon — while preserving `FourZoneNotificationsDrawer` (SSE, claim/release, `/activity` link) and all RGAA 4.1 / E2E `data-testid` contracts.

## Boundaries
- In scope: `FourZoneShellTypes.ts`, `FourZoneTopHeaderSection.tsx`, `FourZoneDirectionCShell.tsx`, `useSidebarAccountSettings.ts`, `ShellUserSettingsModal.tsx`, `ShellContainer.tsx`, FR/EN shell label modules, `bilingualI18nHelpers.ts`, and S1.4 unit tests.
- Out of scope: Modifying `FourZoneNotificationsDrawer.tsx`, `FourZoneHelpAsideColumn.tsx`, Space/Platform/Assistant views, backend APIs, or `../ORCIA-DS`.
- Epic-level Playwright E2E (`E01-REQ-12`, specs `00, 11, 23, 29, 30`) and `gate --profile pre-merge` are verified at Epic 1 closure (not blocked inside S1.4).

## I/O & Contract Changes
| Surface | Input / Prop / Key | Observable Output / Contract |
| --- | --- | --- |
| `FourZoneDirectionCShellLabels` | Optional `themeSwitchToDarkLabel`, `themeSwitchToLightLabel`, `backToCockpitTitle` | Localized aria-label/title copy in FR and EN |
| `FourZoneTopHeaderSectionProps` & `FourZoneDirectionCShellProps` | Optional `theme?: "light" \| "dark" \| "system"`, `onToggleTheme?: () => void` | Renders `data-testid="topbar-theme-toggle"` `OrciaButton` with `moon`/`sun` icon when `onToggleTheme` is provided |
| `FourZoneTopHeaderSection` | `brandName`, `breadcrumbItems`, `searchTriggerPlaceholder` | Renders `w-7 h-7` SVG `brandLogo`, `text-sm` breadcrumb nav, compact search label without duplicate `(⌘K)`, `OrciaButton` Help toggle preserving `disabled`/`aria-current="page"` on `/help`, and intact Notifications button |
| `useSidebarAccountSettings` | `handleUpdatePreferences({ theme })` | Optimistically updates `[data-theme]` at 0ms and reverts on API failure; falls back to current `locale` when response omits locale |
| `ShellUserSettingsModal` | Optional `settings`, `activeTab`, `onSelectTab` | Reuses lifted `ShellContainer` hook (no duplicate `getUserPreferences` fetch) while staying standalone-compatible |
| `bilingualI18nHelpers.ts` | `assertShellAndCockpitLocale` | Expects `"Rechercher…"` / `"Search…"` alongside `⌘K` kbd badge |

</frozen-after-approval>

## Code Map
- `packages/ui/src/primitives/FourZoneShellTypes.ts`: add optional theme/tooltip label & shell prop types.
- `packages/ui/src/primitives/FourZoneTopHeaderSection.tsx`: align header layout, SVG `brandLogo`, `text-sm` breadcrumbs, `menu` icon, compact search trigger, `topbar-theme-toggle`, `OrciaButton` Help toggle, symmetric Notifications trigger.
- `packages/ui/src/primitives/FourZoneDirectionCShell.tsx`: forward `theme` and `onToggleTheme`.
- `apps/web/src/components/useSidebarAccountSettings.ts`: optimistic 0ms `[data-theme]` apply + rollback on error.
- `apps/web/src/components/ShellUserSettingsModal.tsx`: accept optional lifted controller props with standalone wrapper.
- `apps/web/src/components/ShellContainer.tsx`: lift `useSidebarAccountSettings`, compute `handleToggleTheme`, pass to `FourZoneDirectionCShell` and `ShellUserSettingsModal`.
- `apps/web/src/i18n/locales/shell_and_search_labels_{fr,en}.ts`: remove duplicate `(⌘K)` from `searchTriggerPlaceholder`, add theme toggle & home tooltip strings.
- `apps/web/e2e/helpers/bilingualI18nHelpers.ts`: align search trigger assertion with deduplicated label.

## Tasks & Acceptance
1. Write failing unit tests in `packages/ui/src/__tests__/story-s1-4-topbar-alignment.test.tsx` and `apps/web/src/__tests__/story-s1-4-topbar-theme-persistence.test.tsx` covering `E01-REQ-08` and `E01-REQ-09`.
2. Update types, `FourZoneTopHeaderSection`, `FourZoneDirectionCShell`, FR/EN labels, and `bilingualI18nHelpers.ts`.
3. Add optimistic `[data-theme]` update/rollback in `useSidebarAccountSettings.ts`, optional lifted controller in `ShellUserSettingsModal.tsx`, and wire quick theme toggle in `ShellContainer.tsx`.
4. Run targeted Vitest suites, `agent_check.py static`, flash diff review on `stage-diff`, mark ticket `done`, and run `agent_check.py close-story`.

## Verification

### AD-17 Test Delta
| Layer | Status | Targets | Rationale |
| --- | --- | --- | --- |
| L1a | N/A | None | No Python kernel/domain/backend code modified in this UI-only story. |
| L1b | Extend | `packages/ui/src/__tests__/story-s1-4-topbar-alignment.test.tsx`, `apps/web/src/__tests__/story-s1-4-topbar-theme-persistence.test.tsx` | New Vitest suites cover `E01-REQ-08` (SVG `brandLogo`, `text-sm` breadcrumb, deduplicated `⌘K`, `OrciaButton` Help guard, `topbar-theme-toggle` optimistic update + rollback + `PATCH /api/v1/users/me/preferences`) and `E01-REQ-09` (`FourZoneNotificationsDrawer` continuity). |
| L2 | N/A | None | No HTTP route, DB schema, or SQLAlchemy repository changes; existing `PATCH /api/v1/users/me/preferences` contract is reused unchanged. |
| L3 | N/A | None | No DBOS workflow, Dramatiq actor, or Redis stream changes. |
| L4 | N/A | None | No LLM prompt, tool, or deterministic cassette changes. |
| Security | N/A | None | No auth, RBAC, OIDC, or secret handling changes; `readOnlyObserver` header in `useSidebarAccountSettings` and `/help` disabled guard remain preserved. |
| L5 | N/A | None | Deferred to Epic 1 closure (`E01-REQ-12`: Playwright specs `00, 11, 23, 29, 30` and `gate --profile pre-merge`); `bilingualI18nHelpers.ts` search expectation updated proactively. |
