# Tech Lead Report — Story 24.4: Tailwind v4 CSS Layering Overhaul, `OrciaDialog` Modals, Dark RGAA Contrast & Direction C Shell

- **Story:** `24-4-refonte-css-tailwind-tokens-modales-rgaa-contraste-onglets-et-shell` (Epic 24 — Wave 1 `P1–P3` UX / CSS)
- **Date:** 2026-11-20
- **Status:** Done (`done`)
- **Master Plan:** [`sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md)
- **Remediated References:** `REM24-07`, **`USER24-BUG-1`**, **`USER24-BUG-4A`**, **`USER24-BUG-4B`**, **`USER24-BUG-5`** | Findings `UX23-02` (`P1`), `UX23-03` (`P1`), `UX23-04` (`P1`), `UX23-13` (`P2`), `UX23-14` (`P2`), `UX23-16` (double scroll) | Diagnostics `ARCH24-08`, `ARCH24-11`
- **Capability(ies) (`capabilities.yaml`):** `none (cross-cutting Direction C hygiene/ux — protects runtime and failed_e2e capabilities on views CAP-060, CAP-063, CAP-090, CAP-200 prior to campaign 24.7)`
- **Classification:** `ux` (Tailwind v4 CSS cascade, RGAA AA, modals & shell geometry)

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context & Acceptance Criteria
Sally's visual audit across `58` screenshots (`notes-audit-sally-ux.md`) combined with Winston's Tailwind v4 RCA sheet (`notes-audit-winston-architecture.md` `ARCH24-08`) identifies a major CSS regression affecting the Direction C layout and contrast:
1. **Inverted import order & unlayered collisions (`UX23-02`, `UX23-04`, `UX23-13`, `UX23-14`, `ARCH24-08`):** `apps/web/src/main.tsx:1-2` loads `virtual:orcia-tailwind.css` before or in conflict with unlayered manual utility classes (`@layer utilities` missing in `packages/ui/src/styles/tokens.css`, `1,266` L), notably `.flex-col` and `.grid-cols-1` which override `md:flex-row` and `sm:grid-cols-2 xl:grid-cols-4` (`FinopsKpiStrip`, `0` KPI cards, auth forms, and the `/finops` header `Journal d'Activité →`).
2. **Overflowing Agent modal (`UX23-03`):** `AgentDetailAndSandboxModal.tsx` (`318` L) does not use the `OrciaDialog` primitive, lacks `max-h-[82vh]` + scrollable body + sticky footer, and truncates the `@slug`.
3. **Transition & dark RGAA contrast (`UX23-04`, `UX23-13`, `ARCH24-11`):** a `150ms` fade on tabs causes flickering in keyboard/E2E navigation; `FinopsScopePills` diverges in its `[aria-selected="true"]` handling; in dark theme, `--color-sidebar-active-fg` fails the `>= 4.5:1` WCAG ratio.
4. **`#EAF2FB` strip & vertical scroll below workspace screen (`UX23-14`, `UX23-16`, `USER24-BUG-1`):** `FourZoneDirectionCShell.tsx` (`348` L) exposes an empty `#EAF2FB` strip and allows window vertical scrolling (`document.documentElement.scrollHeight > window.innerHeight`) to descend below the workspace screen; the `Accostage` banner does not auto-compact when runs or decisions already exist. A systematic test must be added to the test suite (Vitest + Playwright) to block any Desktop external vertical scroll regression.
5. **`Personnalisation` modal with horizontal tabs & unified Account menu (`USER24-BUG-4A`, `USER24-BUG-4B`, `UX23-02`):**
   - `UserSettingsModalDialog.tsx` displays a vertical list at top-left with a ~220 px gap (`UX23-02`) and the main panel below; it must switch to **horizontal tabs** `.orcia-ds-tabs` / `.orcia-ds-tab` (`aria-orientation="horizontal"`) as in `Mes Espaces` (`USER24-BUG-4A`, replacing the initial 2-column arbitration of `REM24-07`).
   - In the bottom-left Account menu (`SidebarAccountPopover.tsx`), `Personnalisation` and `Paramètres` open the same modal: remove the duplicate `Paramètres` entry (`account-popover-settings-btn`) and keep only `Personnalisation` (`USER24-BUG-4B`).
6. **`Clés IDE & MCP` — true one-time display & clear label (`USER24-BUG-5`):**
   - In `useSidebarAccountSettings.ts`, `lastIssuedPlaintext` is never reset to `null` when closing or switching tabs in the modal, so the banner `Copiez cette clé maintenant : elle ne sera plus jamais affichée` reappears on every reopening.
   - In `UserSettingsMcpTokensTab.tsx` (`L40-42,L236-241`), the label `"IDE MCP (SPACE · default) · pat_mcp_... /api/v1/mcp/spaces/default · 60 RPM"` is confusing; readable French labels without `"default"` fallback or technical `60 RPM` concatenated to the prefix are required.

**Acceptance Criteria:** zero overriding of Tailwind v4 responsive classes (`md:flex-row`, `sm:grid-cols-2 xl:grid-cols-4`), `AgentDetailAndSandboxModal` ported to `OrciaDialog`, WCAG ratio `>= 4.5:1` measured across all dark/light active tokens, strict lock `document.documentElement.scrollHeight <= window.innerHeight + 1` on Desktop (`0` `#EAF2FB` strip, `0` scroll below workspace screen, systematic Vitest + Playwright test), `UserSettingsModalDialog` using `.orcia-ds-tabs` horizontal tabs, Account menu without duplicate `Paramètres`, and `Clés IDE & MCP` secret banner cleared upon modal close with clear French labels.

### 1.2 GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
- `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` (`348` L), `packages/ui/src/components/AgentDetailAndSandboxModal.tsx` (`318` L), `packages/ui/src/primitives/UserSettingsModalDialog.tsx` (`295` L), `packages/ui/src/primitives/finops/FinopsKpiStrip.tsx` (`195` L), `FinopsGovernanceDashboardView.tsx` (`289` L), `apps/web/src/features/finops/index.tsx` (`399` L), and `apps/web/src/main.tsx` (`32` L) were directly inspected along with `@orcia/ui` boundary checks (zero `@tanstack/react-router` or `@orcia/api-client` imports).
- `packages/ui/src/styles/tokens.css` (`1,266` L) impacts all `@orcia/ui` components and all `apps/web` SPA routes.

### 1.3 Refactoring Opportunities & Size Control (`< 350` L)
- **Mandatory split of `packages/ui/src/styles/tokens.css` (`1,266` L >> `400` L threshold):** split into cleanly imported CSS partials (`tokens-palette.css`, `tokens-dark.css`, `components-shell.css`, and removal of redundant manual utility classes in favor of `@orcia/ui` Tailwind v4 or `@layer utilities`) so each file stays `< 350` L.
- **Split / slim down `apps/web/src/features/finops/index.tsx` (`399` L)** and **harmonize on `OrciaDialog`:** reuse the existing `OrciaDialog` component in `@orcia/ui` instead of maintaining a custom modal wrapper in `AgentDetailAndSandboxModal`.

---

## 2. Implementation Plan

### 2.1 Data Layer & Alembic / PostgreSQL 18 Migrations
- No PostgreSQL 18 migration required in this Story (CSS, `@orcia/ui` Design System, and SPA shell scope; integrity of existing tables and migrations verified unchanged).

### 2.2 Hexagonal Core (`orcia-kernel` / `orcia-core`) & Workers
- No changes to the Python core (`packages/orcia-kernel`, `packages/orcia-core`); verify no impact on API and OpenAPI contracts.

### 2.3 FastAPI Backend (`apps/api`) & OpenAPI Contract (`packages/api-client`)
- No API endpoint changes required; verify consistency of typed props expected by `AgentDetailAndSandboxModal`, `FinopsGovernanceDashboardView`, and `UserSettingsModalDialog` (`295` L).

### 2.4 Vite + TanStack Router SPA & Design System (`@orcia/ui` / `apps/web`)
1. **`main.tsx` & `tokens.css` (`REM24-07` / `ARCH24-08`):** load `tokens.css` before `virtual:orcia-tailwind.css` in `apps/web/src/main.tsx:1-2`; split `packages/ui/src/styles/tokens.css` (`1,266` L $\rightarrow$ `< 350` L partials), remove unlayered manual `.flex-col` / `.grid-cols-1` classes that override `md:flex-row` / `sm:grid-cols-2 xl:grid-cols-4`, and wrap any residual utilities in `@layer utilities`.
2. **Agent Modal (`UX23-03`):** migrate `packages/ui/src/components/AgentDetailAndSandboxModal.tsx` (`318` L $\rightarrow$ `< 280` L) to `OrciaDialog` with `max-h-[82vh]`, internal scrollable body, sticky footer, and full `@slug` display.
3. **Tabs & RGAA Contrast (`UX23-04`, `UX23-13`, `ARCH24-11`):** remove the `150ms` transition on tab switches, unify `[aria-selected="true"]` across `FinopsScopePills` and other tab bars, fix `--color-sidebar-active-fg` in dark mode to reach `>= 4.5:1` (and verify all active/hover tokens with zero hex colors outside `tokens*.css`).
4. **Shell Height, Desktop Scroll Lock (`USER24-BUG-1`), Accostage & FinOps (`UX23-14`, `UX23-16`):** lock the Desktop viewport (`height: 100dvh; max-height: 100dvh; overflow: hidden;` on `html, body, #root` and `FourZoneDirectionCShell` with center row `flex-1 min-h-0 overflow-hidden` and inner columns `h-full min-h-0 overflow-y-auto`, removing `calc(100vh - 52px)` and `sticky top: 52px` on Desktop) to prevent any vertical scroll beneath the shell and eliminate the `#EAF2FB` strip; auto-compact `Accostage` when runs/decisions exist; align `Journal d'Activité →` in the `/finops` header (`apps/web/src/features/finops/index.tsx` slimmed to `< 320` L).
5. **`UserSettingsModalDialog` Horizontal Tabs & Account Menu (`USER24-BUG-4A`, `USER24-BUG-4B`, `UX23-02`):**
   - Replace `<nav role="tablist" aria-orientation="vertical">` in `UserSettingsModalDialog.tsx` with the horizontal `.orcia-ds-tabs` / `.orcia-ds-tab` bar (`aria-orientation="horizontal"`, `data-testid="user-settings-tabs"`, `data-testid="user-settings-tab-${tab.key}"`) followed by `<div role="tabpanel">` below, as in `Mes Espaces` (`OrciaDialog` `max-w-3xl`).
   - Remove `account-popover-settings-btn` (`Paramètres`) from `SidebarAccountPopover.tsx` to retain only `account-popover-personalization-btn` (`Personnalisation`), and synchronize `authAndOrgHelpers.ts`, `14-auth-*.spec.ts`, `story-20-3-*.test.tsx`, and `e2e-testids-sync-audit.test.ts`.
6. **`Clés IDE & MCP` — secret reset & readable labels (`USER24-BUG-5`):**
   - In `apps/web/src/components/useSidebarAccountSettings.ts`, call `setLastIssuedPlaintext(null)` on modal close (`!modalOpen`) and when switching away from `MCP_IDE_TOKENS`, and reset `copiedPlaintext` in `UserSettingsMcpTokensTab.tsx`.
   - In `UserSettingsMcpTokensTab.tsx` and `_mcp_token_helpers.py`, replace `IDE MCP (SPACE · ${cleanSlug})` / `· 60 RPM` with clear French labels (`Clé personnelle d'éditeur` or `Clé d'accès éditeur — ${cleanSlug}`) visually separating title, masked prefix, and JSON configuration.

### 2.5 Verification Strategy & 5 Test Layers (`AD-17`)
- **Layer 1 (Python Unit / Static):** keep `pytest` green (including `_mcp_token_helpers.py` tests) and zero hex outside `packages/ui/src/styles/`.
- **Layer 2 (PG18 Integration):** non-regression smoke check of the existing API suite.
- **Layer 3 (React Components / Vitest + JSDOM/CSS):**
  - New systematic test `apps/web/src/__tests__/shell-desktop-viewport-scroll-lock-audit.test.tsx` enforcing CSS/DOM anti-vertical-scroll rules on Desktop shell (`USER24-BUG-1`).
  - Tests for `UserSettingsModalDialog` (`aria-orientation="horizontal"`, `.orcia-ds-tabs`, `USER24-BUG-4A`), `SidebarAccountPopover` (absence of `account-popover-settings-btn`, `USER24-BUG-4B`), `useSidebarAccountSettings` / `UserSettingsMcpTokensTab` (`lastIssuedPlaintext` cleared on close/reopen, zero `IDE MCP (SPACE · default)` / `60 RPM`, `USER24-BUG-5`).
  - Responsive non-collision tests (`FinopsKpiStrip`), `OrciaDialog` contract in `AgentDetailAndSandboxModal`, `[aria-selected="true"]` on `FinopsScopePills`, contrast ratio `>= 4.5:1` on dark/light `--color-sidebar-active-fg`, and `zero-dead-buttons-and-silent-catches-audit.test.tsx` / `e2e-testids-sync-audit.test.ts` audits.
- **Layer 4 (Targeted Playwright E2E):**
  - Added `assertNoDesktopVerticalPageOverflow` in `apps/web/e2e/support/layoutGeometryAssertions.ts` called systematically in `apps/web/e2e/shell.spec.ts` (verifying `scrollHeight <= innerHeight + 1`, `window.scrollTo(0, 99999)` $\rightarrow$ `scrollY === 0`, and `bottom === innerHeight` alignment).
  - `1440×900` geometric verification across `shell.spec.ts`, `01`, `08`, `12`, `13`, `14` (horizontal tabs, absence of `account-popover-settings-btn`, disappearance of `mcp-issued-plaintext-banner` on reopen), `16`.
- **Layer 5 (Static & Build):** `pnpm turbo run lint typecheck test`, Vite `pnpm build` (checking CSS layer order in produced bundle), `pnpm site:check`.

---

## 3. Summary of Changes & Results

> **Status:** Done (`done`) — Validated across all 5 `AD-17` layers with GitNexus re-indexing (`npx gitnexus analyze` + `gitnexus_detect_changes`), CSS/DOM/real-Chromium audits, and `pnpm site:sync && pnpm site:check` synchronization.

### 3.1 Summary Table of Developed and Modified Files

| File / Component | Change Made | Status |
|---|---|---|
| `apps/web/src/main.tsx` & `apps/web/viteTailwindV4Plugin.ts` | Imported `@orcia/ui/styles/tokens.css` before `virtual:orcia-tailwind.css` and switched `@import "tailwindcss/theme" reference;` + `@theme inline reference` (`0` `:root` cycles, `--color-surface-card` preserved at `#FFFFFF`/`#111827`) | `Done` |
| `packages/ui/src/styles/tokens*.css` | Modular split `< 280` L (`tokens.css` 11 L, `tokens-palette.css` 163 L, `tokens-dark.css` 59 L, `tokens-shell.css` 278 L, `tokens-trace.css` 118 L, `tokens-components.css` 276 L, `tokens-overlays.css` 198 L), removed unlayered `.flex-col`/`.grid-cols-1` & `transition` on `.orcia-ds-tab`, dark contrast `--color-sidebar-active-fg: #93C5FD` on `#1E293B` (`8.45:1`), `@media (min-width: 768px)` lock (`position: relative; height: 100dvh; max-height: 100dvh; overflow: hidden;`) | `Done` |
| `packages/ui/src/primitives/FourZoneDirectionCShell.tsx`, `FourZoneSidebarRail.tsx`, `FourZoneHelpAsideColumn.tsx`, `LoginScreenView.tsx`, `ShellAuthFallbackView.tsx` | Desktop lock `relative h-dvh max-h-dvh overflow-hidden`, inner columns `relative h-full min-h-0 overflow-y-auto` without `calc(100vh - 52px)` or `sticky`, mobile `min-h-screen` preserved | `Done` |
| `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` & `apps/web/src/features/cockpit/index.tsx` | `defaultCompact` prop, `data-compact="true"\|"false"`, `accostage-compact-toggle-btn` button, automatic compaction on `/cockpit` whenever a run or arbitration is active | `Done` |
| `packages/ui/src/primitives/UserSettingsModalDialog.tsx`, `SidebarAccountPopover.tsx`, `UserAccountDropdownTypes.ts` | Horizontal tabs `.orcia-ds-tabs` / `.orcia-ds-tab` (`aria-orientation="horizontal"`, `USER24-BUG-4A`) and removal of duplicate `account-popover-settings-btn` (`Paramètres`, `USER24-BUG-4B`) | `Done` |
| `apps/web/src/components/ShellUserSettingsModal.tsx`, `useSidebarAccountSettings.ts`, `packages/ui/src/primitives/UserSettingsMcpTokensTab.tsx`, `packages/orcia-core/src/orcia_core/permissions/_mcp_token_helpers.py` | Reset `lastIssuedPlaintext` and `copiedPlaintext` on close or tab change, clear FR labels (`Clé personnelle d'éditeur` / `Clé d'accès éditeur — <slug>`, `scope-global` fallback) without `IDE MCP (SPACE · default)` or `· 60 RPM` (`USER24-BUG-5`) | `Done` |
| `packages/ui/src/primitives/RadixDesignSystemPrimitives.tsx`, `AgentDetailAndSandboxModal.tsx`, `AgentTestBenchSection.tsx`, `AgentIdentityAndSkillsFields.tsx` *(new, 159 L)* | Migrated `AgentDetailAndSandboxModal` (`204` L) to `OrciaDialog` (`max-h-[82vh]`, `.orcia-ds-dialog-body`, sticky `.orcia-ds-dialog-footer`, full handle `whitespace-nowrap`) | `Done` |
| `packages/ui/src/primitives/finops/FinopsGovernanceDashboardView.tsx`, `apps/web/src/features/finops/index.tsx` & `useFinopsDashboardController.ts` *(new, 271 L)*, `AssistantGovernanceStudioModeB.tsx`, `ContextualHelpSectionsAndFooter.tsx`, `TopHeaderSearchCommand.tsx`, `TopHeaderSearchResultsPane.tsx`, `UserSettingsPassthroughTab.tsx` | Unified `FinopsScopePills` on `role="tab"` + `[aria-selected="true"]` (`0` `.active`), aligned `headerActions`, replaced `text-surface-elevated` on `bg-brand-primary` with `text-[var(--color-primary-foreground)]` | `Done` |
| QA Suites & Guards (`tests/unit/test_story_24_4_mcp_token_labels.py`, `apps/web/src/__tests__/shell-desktop-viewport-scroll-lock-audit.test.tsx`, `packages/ui/src/__tests__/story-24-4-css-modals-contrast-and-tabs.test.tsx`, `css-class-integrity-audit.test.ts`, `e2e-testids-sync-audit.test.ts`, `e2e/support/layoutGeometryAssertions.ts`, `directionCSobrietyAssertions.ts`, `shell.spec.ts`, `03`, `14-auth`) | Desktop anti-scroll lock (`assertNoDesktopVerticalPageOverflow`), Tailwind v4 CSS anti-cycle guard, E2E modal opacity, `account-popover-personalization-btn` alignment & `tokens*.css` audits | `Done` |

### 3.2 Metrics, Coverage & `AD-17` 5-Layer Validation

- **Layer 1a (Python Unit & Audits):** `.venv/bin/pytest tests/unit/test_story_20_3_user_preferences_and_mcp_tokens.py tests/unit/test_story_24_4_mcp_token_labels.py tests/unit/test_codebase_architectural_anti_patterns_audit.py --cov=orcia_core.permissions._mcp_token_helpers --cov-report=term-missing --cov-fail-under=90` $\rightarrow$ **`10 passed`**, coverage **`100.00%`** (`31 stmts, 0 miss, 4 branch, 0 brpart`).
- **Python Static, Architecture & Security:**
  - `.venv/bin/ruff check .`: **PASS** (`All checks passed!`); `.venv/bin/ruff format --check .`: **PASS** (`1309 files already formatted`).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **PASS** (`Success: no issues found in 574 source files`).
  - `.venv/bin/lint-imports`: **PASS** (`Contracts: 5 kept, 0 broken`, `617 files`).
  - `.venv/bin/python scripts/export_openapi.py --check`: **PASS** (`0-diff`).
  - `.venv/bin/pre-commit run detect-secrets --files ...` (Story 24.4 files): **Passed**.
- **Layers 1b & 5 (Vitest, TypeScript & Vite Build):**
  - `pnpm turbo run lint typecheck test`: **PASS (`9 successful, 9 total`)** — `@orcia/api-client`: `3 files / 20 tests`; `@orcia/ui`: `33 files / 131 tests`; `@orcia/web`: `59 files / 233 tests`.
  - `pnpm --filter @orcia/web build`: **PASS** (`dist/assets/index-CPXVz6Q7.css 58.07 kB`, `cycles_count: 0`).
- **Layer 4/5 (Real Playwright E2E `--project=desktop-cockpit --retries=0`, `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-story-24-4`):**
  - `e2e/shell.spec.ts`, `e2e/03-human-led-anchor-and-arbitration.spec.ts`, `e2e/08-agents-skills-persistence.spec.ts`, `e2e/12-finops-and-audit-provenance.spec.ts`, `e2e/12-epic16-reflexive-trace-and-line-inspector.spec.ts`, `e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts`, `e2e/14-auth-2fa-account-and-profile.spec.ts`, `e2e/16-ai-models-reindex-connectors-and-broker.spec.ts` $\rightarrow$ **`15 passed, 2 skipped, 0 failed`** (`3.8m`).
  - Visual inspection of PNG screenshots `shell` (`FirstBootAdminSetupModal` + `1440×900` shell without `#EAF2FB` strip), `08-agents` (opaque `AgentDetailAndSandboxModal` on `OrciaDialog`), and `14-auth` (opaque `UserSettingsModalDialog` horizontal tabs) validated.
- **GitNexus & Documentation / Governance:**
  - `npx gitnexus analyze`: `40,918 nodes | 175,644 edges | 703 clusters | 1492 flows`.
  - `gitnexus_detect_changes(repo: "/home/romain/Documents/Projects/ORCIA", scope: "all")`: `changed_count: 6`, `changed_files: 42`, `affected_count: 1492`, `risk_level: "critical"` (cross-cutting CSS/Shell layer).
  - `scripts/check_implementation_docs.py`, `lint_spine.py`, `pnpm site:sync && pnpm site:check`, and `tests/unit/test_epic23_to_epic24_traceability.py` validated.
