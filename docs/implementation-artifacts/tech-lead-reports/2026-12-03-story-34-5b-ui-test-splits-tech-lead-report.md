# Tech Lead Report — Story 34.5b: Split Monolithic `@orcia/ui` Test Files Under `<= 400` Lines

**Story:** `34-5b-ui-test-splits`
**Date:** 2026-12-03
**Status:** Review

## 1. Needs Analysis

Two monolithic `@orcia/ui` test suites exceed the `[R-CORE-11]` `<= 400`-line maintainability threshold:
1. `packages/ui/src/__tests__/assistant-workspace.test.tsx` (`1,447` lines, 10 `it()` specs across governance, 3-speed routing, streaming/thinking sub-window, citations/tools, folders/history, layout, and telemetry).
2. `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` (`1,134` lines, 11 `it()` specs across 4-zone shell rail/drawer, user settings/account popover, `⌘K` federated search, hybrid contextual help, disabled button indicator, and cockpit decision hub/Day-0 accostage).

Splitting each monolith cleanly by UI domain into `<= 400`-line files—while **deleting** the two original monoliths—satisfies `[R-CORE-11]` and allows `scripts/lint_tests.py` (`check_removed_assertions`) to offset removed assertions against the new sibling test files with zero dropped assertions (`0` `[removed-assert]` violations). In addition, `docs/product/capabilities.yaml` line 823 (`CAP-075` test list) references `packages/ui/src/__tests__/assistant-workspace.test.tsx` and must be updated to `packages/ui/src/__tests__/assistant-workspace-core.test.tsx` so `pnpm site:check` remains green.

## 2. Implementation Plan

1. **Split `packages/ui/src/__tests__/assistant-workspace.test.tsx` into 4 domain files (`<= 400` lines each) and delete the monolith:**
   - `packages/ui/src/__tests__/assistant-workspace-core.test.tsx`: Markdown formatting & jargon stripping (`10.2c`), progressive step thinking & `LIVE_MODEL_REASONING` (`10.2e`), and viewport-locked layout / smart sticky scroll (`10.2f`).
   - `packages/ui/src/__tests__/assistant-workspace-history-and-stream.test.tsx`: Play/Stop toggle, thinking sub-window live timer & partial output (`10.2b`), and 3-tab folders / pinned notes continuity / history search / sharing / turn lock (`10.4`).
   - `packages/ui/src/__tests__/assistant-workspace-citations-and-tools.test.tsx`: 3-speed routing & Redis cache badge (`10.2`), `[S1]/[G1]/[O1]` citation pills & Verrou V5 artifact card (`10.3`), and user bubble, response actions, `@Agent`/`/Skill` autocomplete, `+` document attach, and clickable RAG citation links (`10.2d` stream/tools).
   - `packages/ui/src/__tests__/assistant-workspace-governance.test.tsx`: Mode A 3-tab governance & Mode B deferred check (`10.1`), French governance preferences & explicit save badge (`10.2d` governance), single-model Standard/Approfondi pill & `PLATFORM_ADMIN` purge (`10.2e` model pill/purge), and feedback buttons & telemetry log (`10.2g`).
2. **Split `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` into 4 domain files (`<= 400` lines each) and delete the monolith:**
   - `packages/ui/src/__tests__/four-zone-shell-sidebar-and-drawer.test.tsx`: 4-zone layout & auto-collapse (`9.1`), `SidebarAccountPopover` & `UserSettingsModalDialog` (`20.3`), `DisabledButtonAlertIndicator`, and `[` rail shortcut guard with open `OrciaDialog`.
   - `packages/ui/src/__tests__/four-zone-shell-topbar-and-palette.test.tsx`: Two-Speed Federated Search `⌘K` (`9.3`).
   - `packages/ui/src/__tests__/four-zone-shell-contextual-help.test.tsx`: Hybrid Contextual Help (`9.5`), `ContextualInfoTriggerButton` (`ⓘ`) highlight, and Zone 3/Zone 4 scroll isolation + active section pinning.
   - `packages/ui/src/__tests__/cockpit-decision-hub.test.tsx`: Streamlined Cockpit KPIs / Tie-Break / Focus Review Workshop (`9.1`), unified 6-milestone `ProgressiveDay0AccostageBanner` (`25.1`), and calm empty state (`33.4`).
3. **Update capability reference:**
   - `docs/product/capabilities.yaml` line 823: update `packages/ui/src/__tests__/assistant-workspace.test.tsx` to `packages/ui/src/__tests__/assistant-workspace-core.test.tsx`.
4. **Verify:**
   - Line counts `<= 400` on all 8 split files, `pnpm --filter @orcia/ui typecheck`, `pnpm --filter @orcia/ui test`, `.venv/bin/python scripts/lint_tests.py`, and `pnpm site:check`.

## 3. Summary of Changes

### Modified / Created / Deleted Files (11 Implementation Files + 1 TLR)
1. **Deleted** `packages/ui/src/__tests__/assistant-workspace.test.tsx` (`1,447` lines) — replaced by 4 domain files (`1,482` lines total, `0` dropped assertions):
   - **Created** `packages/ui/src/__tests__/assistant-workspace-core.test.tsx` (`390` lines) — Markdown rendering & jargon stripping (`10.2c`), progressive step thinking & `LIVE_MODEL_REASONING` (`10.2e`), viewport-locked layout & smart sticky scroll (`10.2f`).
   - **Created** `packages/ui/src/__tests__/assistant-workspace-history-and-stream.test.tsx` (`328` lines) — Play/Stop generation toggle, thinking sub-window live timer & partial output (`10.2b`), 3-tab folders / pinned notes continuity / history search / sharing / turn lock (`10.4`).
   - **Created** `packages/ui/src/__tests__/assistant-workspace-citations-and-tools.test.tsx` (`373` lines) — 3-speed routing & Redis cache badge (`10.2`), `[S1]/[G1]/[O1]` citation pills & Verrou V5 artifact card (`10.3`), user bubble, response actions, `@Agent`/`/Skill` autocomplete, `+` document attach, and clickable RAG citation links (`10.2d`).
   - **Created** `packages/ui/src/__tests__/assistant-workspace-governance.test.tsx` (`391` lines) — Mode A 3-tab governance & Mode B deferred check (`10.1`), French governance preferences & explicit Save badge (`10.2d`), single-model Standard/Approfondi pill & `PLATFORM_ADMIN` purge (`10.2e`), feedback buttons & telemetry log (`10.2g`).
2. **Deleted** `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` (`1,134` lines) — replaced by 4 domain files (`1,163` lines total, `0` dropped assertions):
   - **Created** `packages/ui/src/__tests__/four-zone-shell-sidebar-and-drawer.test.tsx` (`374` lines) — 4-zone layout & auto-collapse (`9.1`), `SidebarAccountPopover` & `UserSettingsModalDialog` (`20.3`), `DisabledButtonAlertIndicator`, and `[` rail shortcut guard with open `OrciaDialog`.
   - **Created** `packages/ui/src/__tests__/four-zone-shell-topbar-and-palette.test.tsx` (`156` lines) — Two-Speed Federated Search `⌘K` (`9.3`).
   - **Created** `packages/ui/src/__tests__/four-zone-shell-contextual-help.test.tsx` (`376` lines) — Hybrid Contextual Help (`9.5`), `ContextualInfoTriggerButton` (`ⓘ`) highlight, and Zone 3/Zone 4 scroll isolation + active section pinning.
   - **Created** `packages/ui/src/__tests__/cockpit-decision-hub.test.tsx` (`257` lines) — Streamlined Cockpit KPIs / Tie-Break / Focus Review Workshop (`9.1`), unified 6-milestone `ProgressiveDay0AccostageBanner` (`25.1`), and calm empty state (`33.4`).
3. **Modified** `docs/product/capabilities.yaml` (line 823) — updated `CAP-075` test path from `packages/ui/src/__tests__/assistant-workspace.test.tsx` to `packages/ui/src/__tests__/assistant-workspace-core.test.tsx`.
4. **Created** `docs/implementation-artifacts/tech-lead-reports/2026-12-03-story-34-5b-ui-test-splits-tech-lead-report.md` — Story 34.5b Tech Lead Report.

### Verification Results
- Line count check (`wc -l packages/ui/src/__tests__/assistant-workspace*.test.tsx packages/ui/src/__tests__/four-zone-*.test.tsx packages/ui/src/__tests__/cockpit-decision-hub.test.tsx`): all 8 split files `<= 391` lines (`<= 400` L limit).
- Assertion parity check (`old_expects=289`, `new_expects=289`): `0` dropped assertions.
- `pnpm --filter @orcia/ui typecheck`: **PASS** (`tsc --noEmit` exit `0`).
- `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/ui test -- --reporter=dot`: **PASS** (`49` test files, `167` tests passed in `15.70s`).
- `.venv/bin/python scripts/lint_tests.py`: **PASS** (`0` strict violations; `0` `[removed-assert]`).
- `pnpm site:check`: `[capabilities] 66/66 capacités live référencent au moins un test (0 sans test) · E2E fonctionnels: 63/63 · UJ: 20/20`; reports only `tech-lead-reports/README.md` out-of-sync due to the newly added TLR (per story rule, `tech-lead-reports/README.md` is not edited in-branch).
