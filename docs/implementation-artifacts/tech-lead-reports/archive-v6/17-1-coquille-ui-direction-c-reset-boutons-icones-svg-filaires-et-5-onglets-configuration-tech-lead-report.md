# Tech Lead Report — Story 17.1: Direction C UI Shell — Button Reset, Monochrome Wireframe SVG Icons, Collapse Bar & 5 Configuration Tabs

- **Date**: `2026-11-11`
- **Author**: ORCIA Tech Lead / Senior Dev Team
- **Scope**: `Story 17.1` (`17-1-coquille-ui-direction-c-reset-boutons-icones-svg-filaires-et-5-onglets-configuration` — Epic 17: IAM Governance Redesign, Organizational Hierarchy & Direction C UI Shell)
- **Status**: `completed`
- **Capability(ies)**: `CAP-058`, `CAP-060`, `CAP-100`
- **Classification**: `ux` / `feature`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business Objective & Acceptance Criteria

**Story 17.1** aligns the 4-zone application shell (`FourZoneDirectionCShell`), the centralized icon system (`@orcia/ui`), and the `/settings` screen with **Direction C (`DESIGN.md` / `EXPERIENCE.md`)** visual and governance standards:

1. **CA-17.1.1 — `<button>` CSS Reset & Direction C Visual Harmonization**:
   - Remove default browser borders (`2px outset`) on `<button>` elements via an `@layer base` rule in `packages/ui/src/styles/tokens.css`, ensuring sidebar navigation buttons have a transparent background at rest, a subtle hover (`--color-bg-secondary`), and a restrained active state (`--color-action-primary-subtle` + `--color-action-primary`), without overriding utility classes or `.orcia-ds-*`.
   - Visually align the sidebar footer actions (`Mon Compte` / My Account and `Documentation`) with the exact styling of the 8 primary navigation entries.
   - Enhance the `.orcia-ds-btn-danger` semantic variant around the `--color-stale-crimson` (`#DC2626`) token with AA contrast, `:hover:not(:disabled)` state, `:focus-visible` ring, and `:disabled` state.

2. **CA-17.1.2 — 16px Monochrome Wireframe SVG Icon Registry & Clean Collapse Bar**:
   - Switch visual rendering of `<OrciaIcon />` (`packages/ui/src/components/icons/`) to `16px` monochrome wireframe `<svg>` vector paths (`viewBox="0 0 24 24"`, `fill="none"`, `stroke="currentColor"`, `strokeWidth={1.75}`, `strokeLinecap="round"`, `strokeLinejoin="round"`, `aria-hidden="true"` by default), while preserving the `getOrciaIconGlyph()` export and reactivity of the `ORCIA_ICONS` registry.
   - Add dedicated icon keys for the shell and the 5 configuration tabs: `nav.collapse`, `nav.expand`, `nav.account`, `settings.org`, `settings.iam`, `settings.models`, `settings.connectors`, `settings.packs`.
   - Redesign the top Sidebar collapse banner: in expanded mode (`240px`), aligned header row with wireframe icon `nav.collapse`, clean label (`Replier le menu` / `Collapse menu`, without trailing stray parentheses `([)`) and right-aligned keyboard badge `<kbd>[</kbd>`; in collapsed mode (`68px`), centered `nav.expand` icon button with explicit `title` / `aria-label` (`Déplier le menu ([)`).

3. **CA-17.1.3 — 5 Adaptive Tabs in `/settings`, Dynamic Role & `Mon Compte` Entry**:
   - Replace the 6 legacy `/settings` tabs with **5 adaptive tabs** eliminating duplicates with `/processes` (Process Studio) and `/workspaces` (Glossary & Rules):
     1. `organization` (**Organization**) — Divisions/BU & Teams hierarchy (`SettingsOrganizationUnitsBlock`), separated from permissions.
     2. `iam` (**Accounts & Permissions**) — IAM permission rules (`SettingsIamPermissionsSection`), separated from the org chart.
     3. `models` (**AI Models**) — LLM tier configuration and test bench.
     4. `connectors` (**Connectors & SSO**) — document sources and external connectors.
     5. `packs` (**Business Packs**) — business pack catalog and activation.
   - Remove the hardcoded `useState(["create", "read", "update", "delete", "execute", "grant"])` in `settings.tsx` in favor of a typed `useAuthSessionStore` store and the pure resolver `resolveSettingsAccess(session)`:
     - `PLATFORM_ADMIN` and `SECOPS` (outside observer mode): access to all 5 tabs + full administration verbs.
     - `BU_LEAD` and `TEAM_LEAD` (outside observer mode): adaptive display limited to the 2 tabs `organization` and `iam` + management verbs within their scope.
     - `CONTRIBUTOR` and `OBSERVER` (`READ_ONLY_OBSERVER` or `readOnlyObserver === true`): `allowedVerbs = ["read"]` only, mutation controls hidden/disabled, and an explicit read-only banner with quick access button to `Mon Compte` (`UserSettingsModal`).
   - Replace the hardcoded `userHatLabel="Administrateur de la plateforme"` in `ShellContainer.tsx` with a localized dynamic resolution (`FR`/`EN`), remove raw `(s)` plurals (`Équipe(s)`, `Direction(s)`, `Espace(s)`), and add a dedicated `Mon Compte` (`nav.account`) entry in the Sidebar footer opening `UserSettingsModal` just like the Topbar profile control.

### 1.2 Architecture Decisions & Applicable UX Specifications

- **`AD-19` & `@orcia/ui` Isolation**: All visual components (`FourZoneDirectionCShell`, `OrciaIcon`, `UserAccountDropdownAndSettingsModal`) and CSS tokens (`tokens.css`) remain strictly confined within `packages/ui` with zero dependencies on `@tanstack/react-router` or `@orcia/api-client`.
- **Direction C (`DESIGN.md` / `EXPERIENCE.md`)**: Zero hex colors outside `packages/ui/src/styles/tokens.css`; `--color-human-led-violet` (`#6D28D9`) token strictly reserved for `HumanLedAnchorCard.tsx`; monochrome `currentColor` icons inheriting the semantic color of parent text.
- **Internationalization (`FR` default, `FR`/`EN` parity)**: All new labels (5 `/settings` tabs, subtitle, governance roles, collapse bar, `Mon Compte` entry, read-only banner, inflected plurals) are centralized in `apps/web/src/i18n/locales/`.

### 1.3 GitNexus Impact Analysis (Symbols & Upstream/Downstream Dependencies)

| Analyzed Symbol / Module | Source File | Upstream Callers | Risk Level | Tech Lead Decision |
| :--- | :--- | :--- | :---: | :--- |
| `FourZoneDirectionCShell` | `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` | `InnerShellContainer` $\rightarrow$ `ShellContainer` $\rightarrow$ `RootLayoutComponent` (`3` non-test callers) | `LOW` | Preserve public signature of `FourZoneDirectionCShellProps` and `ORCIA_EIGHT_MENU_ICON_NAMES`; split the file (`753` lines $\rightarrow$ `< 350` lines) by extracting TopHeaderBar and NotificationsDrawer. |
| `OrciaIcon` / `ORCIA_ICONS` | `packages/ui/src/components/icons/{OrciaIcon.tsx,iconRegistry.ts}` | `39` UI & Web components + `icon-registry-centralization.test.tsx` | `MEDIUM` | Preserve `ORCIA_ICONS`, `getOrciaIconDefinition`, `getOrciaIconGlyph`, `data-orcia-icon`, and `aria-hidden`; place vector paths in `packages/ui/src/components/icons/iconSvgPaths.ts` (allowed by Audit Gate 1). |
| `UserAccountDropdownAndSettingsModal` | `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` | `ShellContainer.tsx` + RGAA / Shell tests | `LOW` | Add optional controlled open state `modalOpen` / `onModalOpenChange` and localized labels for the 6 governance roles; split (`633` lines $\rightarrow$ `< 395` lines). |
| `SettingsRoutePage` | `apps/web/src/routes/settings.tsx` | TanStack Route `/settings` (`router.tsx`) | `LOW` | Replace the 6 tabs with the 5 adaptive tabs governed by `resolveSettingsAccess(session)`; separate `organization` and `iam`. |

### 1.4 Refactoring Opportunities & Identified Technical Debt

1. **Strict Line-Count Control (`< 400` lines per created/refactored file)**:
   - `FourZoneDirectionCShell.tsx` (`753` lines) combines TopHeaderBar, the `420px` notifications drawer, the `240px/68px` Sidebar, and the 4-zone grid $\rightarrow$ extract `FourZoneSidebarRail.tsx`, `FourZoneTopHeaderSection.tsx`, and `FourZoneNotificationsDrawer.tsx`.
   - `UserAccountDropdownAndSettingsModal.tsx` (`633` lines) combines the quick dropdown menu and the 4-tab RGAA modal $\rightarrow$ extract `UserAccountDropdownMenu.tsx` and `UserSettingsModalDialog.tsx`.
   - `ShellContainer.tsx` (`560` lines) combines the 2-speed federated search modal and the 4-zone assembly $\rightarrow$ extract `ShellFederatedSearchModal.tsx`.
   - `SettingsOrganizationUnitsBlock.tsx` and `SettingsIamOrganizationSection.tsx` $\rightarrow$ clean separation between `SettingsOrganizationUnitsBlock.tsx` + `SettingsOrganizationUnitRow.tsx` for tab 1 `organization` and `SettingsIamOrganizationSection.tsx` + `SettingsIamGrantsList.tsx` for tab 2 `iam`.
2. **Plural Agreement Extraction (`formatCountNoun`)**: Shared pure utility in `authSessionStore.ts` eliminating all raw `(s)` suffixes (`Équipe(s)`, `Direction(s)`, `Espace(s)`, `règle(s)`) in `SettingsOrganizationUnitsBlock`, `SettingsIamGrantsList`, and `platformSetupStore`.
3. **Continuity Toward `Story 17.2` and `Story 17.3`**: The `useAuthSessionStore` store and `resolveSettingsAccess` contract directly prepare the PostgreSQL RBAC/org-chart server wiring in `Story 17.2` and full account management in `Story 17.3` with zero subsequent breaking refactoring. No additional intermediate `17.1a` ticket is needed.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/`)
- No Alembic migration required for `Story 17.1` (scope limited to Direction C UI Shell, `@orcia/ui` Design System, and `/settings` display governance; SQL changes for recursive org charts and accounts belong to Stories `17.2` and `17.3`).

### 2.2 Hexagonal Core & Workers (`packages/orcia-core`, `packages/orcia-connectors`, `apps/worker`)
- No changes in backend Python packages.

### 2.3 FastAPI Backend & OpenAPI Contract (`apps/api`, `packages/api-client`)
- No FastAPI endpoint changes or OpenAPI regeneration required in `Story 17.1`.

### 2.4 Vite + TanStack Router SPA Interface (`packages/ui`, `apps/web` — Direction C)
1. **CSS Design System (`packages/ui/src/styles/tokens.css`)**:
   - Add `@layer base` resetting `button` (`border: 0; background-color: transparent; color: inherit; font: inherit; cursor: pointer;`).
   - Add semantic classes `.orcia-sidebar-nav-btn`, `.orcia-sidebar-rail-header`, `.orcia-kbd-badge`, and enhance `.orcia-ds-btn-danger` (`:hover:not(:disabled)`, `:focus-visible`, `:disabled`).
2. **Wireframe SVG Icon System (`packages/ui/src/components/icons/`)**:
   - Create `iconSvgPaths.ts` containing `24×24` vector paths (`stroke="currentColor"`, `strokeWidth={1.75}`) for all `106` semantic keys (`98` existing keys + `nav.collapse`, `nav.expand`, `nav.account`, `settings.org`, `settings.iam`, `settings.models`, `settings.connectors`, `settings.packs`).
   - Update `iconRegistry.ts` and `OrciaIcon.tsx` to render a `16px` monochrome wireframe `<svg>` by default while keeping `getOrciaIconGlyph()` and `ORCIA_ICONS` reactivity.
3. **4-Zone Shell & Account Modal (`packages/ui/src/primitives/`)**:
   - Split `FourZoneDirectionCShell.tsx` (`322` lines) + `FourZoneSidebarRail.tsx` (`218` lines) + `FourZoneTopHeaderSection.tsx` (`244` lines) + `FourZoneNotificationsDrawer.tsx` (`173` lines) with a clean collapse bar (`<OrciaIcon name="nav.collapse" />` + label without `([)` + `<kbd>[</kbd>` when expanded; centered `nav.expand` button with `title`/`aria-label` `"Déplier le menu ([)"` in `68px` rail mode), `renderSidebarFooter` slot, and navigation buttons free of stray borders.
   - Split `UserAccountDropdownAndSettingsModal.tsx` (`393` lines) + `UserAccountDropdownMenu.tsx` (`144` lines) + `UserSettingsModalDialog.tsx` (`184` lines) + support for controlled opening `modalOpen` / `onModalOpenChange` and the 6 localized governance roles (`FR`/`EN`).
4. **RBAC Session Store, ShellContainer & `/settings` (`apps/web/src/`)**:
   - Create `apps/web/src/stores/authSessionStore.ts` (`216` lines: `useAuthSessionStore`, `resolveSettingsAccess`, `resolveSessionHatLabel`, `formatCountNoun`, `SETTINGS_TAB_ICON_NAMES`) with clean reset in `vitest.setup.ts`.
   - Update `FR`/`EN` dictionaries (`shell_and_search_labels.ts`, `admin_and_studio_labels.ts`).
   - Split `ShellContainer.tsx` (`384` lines) + `ShellFederatedSearchModal.tsx` (`205` lines): dynamic localized `userHatLabel`, aligned `Mon Compte` (`sidebar-open-my-account-btn`, `nav.account`) and `Documentation` (`open-orcia-showcase-site-btn`, `bookOpen`) buttons in the Sidebar footer.
   - Refactor `apps/web/src/routes/settings.tsx` (`243` lines) and split `SettingsOrganizationUnitsBlock.tsx` (`337` lines) + `SettingsOrganizationUnitRow.tsx` (`155` lines) and `SettingsIamOrganizationSection.tsx` (`398` lines) + `SettingsIamGrantsList.tsx` (`171` lines) around the 5 adaptive tabs (`organization`, `iam`, `models`, `connectors`, `packs`), `.orcia-ds-btn-danger` on destructive actions, zero raw `(s)`, and a read-only banner with direct access to `Mon Compte`.
5. **TDD Tests (`packages/ui` & `apps/web`)**:
   - Create `packages/ui/src/__tests__/story-17-1-wireframe-icons-and-shell-rail.test.tsx` (`198` lines) and `apps/web/src/__tests__/story-17-1-settings-5-tabs-and-rbac.test.tsx` (`229` lines), and align tab/SVG icon migration assertions in `i18n-and-shell.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `icon-registry-centralization.test.tsx`, `four-zone-shell-and-cockpit.test.tsx`, `assistant-workspace.test.tsx`, and `agents-and-skills.test.tsx`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created & Modified Files

| File | Action | Line Count | Role & Responsibility |
| :--- | :---: | :---: | :--- |
| `packages/ui/src/styles/tokens.css` | Modified | `~340` lines | `@layer base { button }` reset, `.orcia-sidebar-rail-header`, `.orcia-sidebar-nav-btn`, `.orcia-kbd-badge` classes, and `.orcia-ds-btn-danger` variant (`--color-stale-crimson` `#DC2626`). |
| `packages/ui/src/components/icons/iconSvgPaths.ts` | Created | `119` lines | `24×24` monochrome wireframe vector paths for all `106` `OrciaIconName` keys. |
| `packages/ui/src/components/icons/iconRegistry.ts` | Modified | `286` lines | Added `nav.collapse`, `nav.expand`, `nav.account`, `settings.org`, `settings.iam`, `settings.models`, `settings.connectors`, `settings.packs` + `svgPaths`. |
| `packages/ui/src/components/icons/OrciaIcon.tsx` | Modified | `80` lines | `16px` wireframe `<svg>` rendering (`viewBox="0 0 24 24"`, `fill="none"`, `stroke="currentColor"`, `strokeWidth={1.75}`, `aria-hidden="true"`). |
| `packages/ui/src/components/icons/index.ts` & `packages/ui/src/index.ts` | Modified | `14` / `205` lines | Clean re-export of icon types/helpers and the 6 localized governance role labels. |
| `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` | Modified | `322` lines | Decoupled Direction C 4-zone shell (`< 350` lines) with `renderSidebarFooter`. |
| `packages/ui/src/primitives/FourZoneSidebarRail.tsx` | Created | `218` lines | Clean collapse bar (`nav.collapse` + `<kbd>[</kbd>` expanded; `nav.expand` centered in `68px` rail), 8 borderless entries, and footer. |
| `packages/ui/src/primitives/FourZoneTopHeaderSection.tsx` | Created | `244` lines | Direction C top header extracted from `FourZoneDirectionCShell`. |
| `packages/ui/src/primitives/FourZoneNotificationsDrawer.tsx` | Created | `173` lines | `420px` notifications drawer extracted from `FourZoneDirectionCShell`. |
| `packages/ui/src/primitives/UserAccountDropdownAndSettingsModal.tsx` | Modified | `393` lines | Controlled opening `modalOpen`/`onModalOpenChange` and `ROLE_DISPLAY_LABELS_FR`/`EN` dictionaries for the 6 governance roles. |
| `packages/ui/src/primitives/UserAccountDropdownMenu.tsx` | Created | `144` lines | Profile quick dropdown menu extracted under `< 200` lines. |
| `packages/ui/src/primitives/UserSettingsModalDialog.tsx` | Created | `184` lines | 4-tab RGAA `Mon Compte` modal extracted under `< 200` lines. |
| `apps/web/src/stores/authSessionStore.ts` | Created | `216` lines | Typed `useAuthSessionStore` store, pure `resolveSettingsAccess`, `resolveSessionHatLabel`, `formatCountNoun`, and `SETTINGS_TAB_ICON_NAMES`. |
| `apps/web/src/components/ShellContainer.tsx` | Modified | `384` lines | Dynamic localized `userHatLabel`, shared control of `UserSettingsModal`, and Sidebar entries `Mon Compte` + `Documentation`. |
| `apps/web/src/components/ShellFederatedSearchModal.tsx` | Created | `205` lines | `⌘K` federated search modal extracted from `ShellContainer`. |
| `apps/web/src/routes/settings.tsx` | Modified | `243` lines | 5 adaptive tabs (`organization`, `iam`, `models`, `connectors`, `packs`), removal of `workflows`/`glossary` duplicates, read-only banner + `Mon Compte` access. |
| `apps/web/src/routes/SettingsOrganizationUnitsBlock.tsx` & `SettingsOrganizationUnitRow.tsx` | Modified / Created | `337` / `155` lines | Tab 1 `Organization` dedicated to Divisions (BU) & Teams, `.orcia-ds-btn-danger` deletion, and proper plural agreement. |
| `apps/web/src/routes/SettingsIamOrganizationSection.tsx` & `SettingsIamGrantsList.tsx` | Modified / Created | `398` / `171` lines | Tab 2 `Accounts & Permissions` dedicated to IAM rules, read-only disablement (`canMutate`), `.orcia-ds-btn-danger` deletion. |
| `apps/web/src/routes/SettingsSecondaryTabsSection.tsx` & `apps/web/src/components/platformSetupStore.tsx` | Modified | `215` lines | Cleanup of removed tabs (`workflows`, `glossary`), `<OrciaIcon name="settings.connectors" />` icon, and removal of raw `(s)` suffixes. |
| `apps/web/src/i18n/locales/{shell_and_search_labels.ts,admin_and_studio_labels.ts}` | Modified | `314` / `203` lines | Full `FR`/`EN` parity for the 5 `/settings` tabs, collapse bar, read-only banner, and Sidebar footer. |
| `packages/ui/src/__tests__/story-17-1-wireframe-icons-and-shell-rail.test.tsx` | Created | `198` lines | Unit tests `CA-17.1.1` & `CA-17.1.2` (`tokens.css` CSS reset, `.orcia-ds-btn-danger`, `106` `<svg>` icons, `240px`/`68px` collapse bar, `modalOpen`). |
| `apps/web/src/__tests__/story-17-1-settings-5-tabs-and-rbac.test.tsx` | Created | `229` lines | Unit & rendering tests `CA-17.1.3` (RBAC matrix for 6 governance roles + `readOnlyObserver`, `organization`/`iam` separation, zero raw `(s)`, opening `Mon Compte` from Sidebar). |
| `docs/implementation-artifacts/sprint-status.yaml` & `docs/product/capabilities.yaml` | Modified | — | `17-1` $\rightarrow$ `done`, `17-2` $\rightarrow$ `ready-for-dev`; updated `CAP-058` & `CAP-060` + `/showcase` sync. |

### 3.2 Quality Metrics & Gate Validation (`AD-17` & CI Guardrails)

- **Component Unit & Integration Tests (`@orcia/ui`)**: `18/18` test files passing (`77/77` green tests), including `story-17-1-wireframe-icons-and-shell-rail.test.tsx` and `icon-registry-centralization.test.tsx`.
- **Unit, Route Integration & Guardrail Tests (`@orcia/web`)**: `10/10` test files passing (`58/58` green tests), including `story-17-1-settings-5-tabs-and-rbac.test.tsx`, `design-system-look-and-feel-isolation.test.tsx` (zero hex outside `tokens.css`, `#6D28D9` exclusive to `HumanLedAnchorCard.tsx`), `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `i18n-and-shell.test.tsx`, and `orcia-showcase-site.test.tsx`.
- **Static Quality & Architecture**:
  - `pnpm turbo run lint typecheck test`: `0` ESLint errors, `0` TypeScript errors (`tsc --noEmit`), `100%` of suites green.
  - `pnpm site:sync && pnpm site:check`: `0` drift across `capabilities.yaml`, `tech-lead-reports/README.md`, `orciaSiteManifest.ts`, and `docs/site-catalog/index.html`.
  - `.venv/bin/ruff check .` & `lint_spine.py`: `0` issues (`0 findings`, no third-party dependencies added).
