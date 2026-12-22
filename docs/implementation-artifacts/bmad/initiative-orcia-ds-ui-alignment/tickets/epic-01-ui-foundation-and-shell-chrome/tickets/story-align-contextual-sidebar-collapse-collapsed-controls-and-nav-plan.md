---
title: "Align Contextual Sidebar Collapse, Collapsed Controls & Navigation Labels"
type: feature
ticket: '3'
created: '2026-12-20'
status: done
baseline_revision: 'd30b0fa519d1c0737b07338b6e7151e374134c08' # pragma: allowlist secret
risk: medium
context:
  - packages/ui/src/primitives/FourZoneShellTypes.ts
  - packages/ui/src/primitives/FourZoneSidebarRail.tsx
  - packages/ui/src/primitives/ContextualSidebarPlatformMode.tsx
  - packages/ui/src/primitives/ContextualSidebarSpaceMode.tsx
  - packages/ui/src/primitives/SpaceSwitcherPopover.tsx
  - packages/ui/src/primitives/SidebarAccountPopover.tsx
  - apps/web/src/components/ShellContainer.tsx
  - apps/web/src/components/shellPresets.ts
  - apps/web/src/i18n/locales/shell_space_mode_labels_fr.ts
  - apps/web/src/i18n/locales/shell_space_mode_labels_en.ts
---

# Plan: S1.3 — Align Contextual Sidebar Collapse, Collapsed Controls & Navigation Labels

<frozen-after-approval>

## Intent
Align `FourZoneSidebarRail`, `ContextualSidebarPlatformMode`, `ContextualSidebarSpaceMode`, `SpaceSwitcherPopover`, and FR/EN contextual shell labels with `ORCIA-DS@42855a5`'s `Sidebar.tsx` layout without copy-pasting or weakening ORCIA's real auth, RBAC, Day-0 disabled tooltips, or `SidebarAccountPopover`.

## Boundaries
- **In scope:** Inline Space-mode collapse button beside back link (expanded) and stacked centered controls (`64px` collapsed), collapsed Space Switcher popover (`w-64`), collapsed Platform `+` button, collapsed Space unread/pending indicator dots, Platform `glossary` (`Mon Glossaire` / `My Glossary`) and Space Configuration `process-studio` (`Processus` / `Processes`) entries, and `Mon Travail` / `My Work` labels.
- **Out of scope:** New `/glossary` route (`S4.1`), new `/spaces/$workspaceId/process-studio` route (`S5.2`), TopBar changes (`S1.4`), `CreateWorkspaceModal` / Command Palette (`S1.5`), any mutation to `../ORCIA-DS` or `main`.
- **Route safety:** Platform `glossary` routes to `/organization?tab=glossary` until `S4.1`; Space `process-studio` routes to `/spaces/${workspaceId}/processes` until `S5.2`.

## I/O & Contract Changes
| Surface | Before | After |
| --- | --- | --- |
| `PlatformSectionKey` | `cockpit \| organization \| finops \| admin \| help` | Adds `glossary` (`bookOpen` icon; Day-0 disabled with `organization` reason) |
| `SpaceSectionKey` | 9 sections | Adds `process-studio` (`slidersHorizontal` icon) in Configuration group |
| `ShellSpaceSummaryItem` | `pendingReviewsCount`, `connectedSourcesCount`, `activePacksCount` | Adds optional `pendingProcessesCount?: number`, `hasUnreadProcessStateChange?: boolean` |
| `SpaceSwitcherPopoverProps` | Expanded only | Adds optional `railCollapsed?: boolean` (`64px` icon trigger, `left-0 w-64` popover) |
| `ContextualSidebarSpaceModeProps` | No inline collapse | Adds optional `collapseLabel`, `expandLabel`, `onToggleRailCollapsed`, `isDrawerVariant` |
| Space mode FR/EN labels | `TRAVAIL` / `WORK`, short names (`Assistant`, `Processus`, ...) | `MON TRAVAIL` / `MY WORK`, `Mon Assistant` / `My Assistant`, `Mes Processus` / `My Processes`, `Mes Revues` / `My Reviews`, `Mes Livrables` / `My Deliverables`, `Mes Sources` / `My Sources`, `Processus` / `Processes` (`process-studio`), `Mon Glossaire` / `My Glossary` |
| Account footer | `SidebarAccountPopover` | Preserved unchanged; zero demo role switcher |

</frozen-after-approval>

## Code Map
- `packages/ui/src/primitives/FourZoneShellTypes.ts`: Extend `PlatformSectionKey`, `SpaceSectionKey`, icon maps, and optional `ShellSpaceSummaryItem` process indicator fields.
- `packages/ui/src/primitives/FourZoneSidebarRail.tsx`: Skip separate top collapse row in desktop Space mode; forward toggle props to `ContextualSidebarSpaceMode`; map `glossary` Day-0 disabled reason and fallback labels.
- `packages/ui/src/primitives/ContextualSidebarPlatformMode.tsx`: Add `glossary` to `PLATFORM_SECTIONS_ORDER`; keep `sidebar-new-space-btn` centered when `railCollapsed`.
- `packages/ui/src/primitives/ContextualSidebarSpaceMode.tsx`: Inline collapse beside back link (expanded) / stacked centered (collapsed); always mount `SpaceSwitcherPopover`; add `process-studio` to Config group; render `processes` unread/pending and `reviews` amber indicator dots in collapsed rail (and expanded process badge/dot).
- `packages/ui/src/primitives/SpaceSwitcherPopover.tsx`: Support `railCollapsed` centered icon button and `left-0 w-64` popover.
- `apps/web/src/i18n/locales/shell_space_mode_labels_{fr,en}.ts`: Update `spaceWorkGroupLabel`, `platformSections.glossary`, and `spaceSections`.
- `apps/web/src/components/ShellContainer.tsx`: Map `glossary` to `/organization?tab=glossary` and `process-studio` to `/spaces/${id}/processes`.
- `apps/web/src/components/shellPresets.ts`: Map `/ontology`/`/glossary` to `glossary` platform section and `process-studio` in exhaustive switches.
- Tests: `packages/ui/src/__tests__/story-33-1-contextual-shell-and-drawer.test.tsx`, `apps/web/src/__tests__/direction-c-shell-mobile-companion-and-dynamic-help.test.tsx`, `apps/web/src/__tests__/shell-day0-and-f5-navigation.test.tsx`.

## Tasks & Acceptance
1. Update `@orcia/ui` types, sidebar rail, platform/space mode panels, and `SpaceSwitcherPopover` using `<OrciaIcon />` and CSS tokens only (zero `lucide-react`, raw hex, `rgba()`, or `text-white`).
2. Update FR/EN contextual shell locales, `ShellContainer` route handlers, and `shellPresets` mappings while preserving real RBAC, `readOnlyObserver`, Day-0 disabled tooltips, and `SidebarAccountPopover`.
3. Update and extend Vitest suites to verify `E01-REQ-06a` (expanded inline collapse + `64px` switcher, `+`, indicator dots), `E01-REQ-06b` (FR/EN `Mon Glossaire`, `Mon Travail`, `Processus`), and `E01-REQ-07` (`SidebarAccountPopover` real identity and zero demo role switcher).
4. Run targeted Vitest suites, `agent_check.py static`, `stage-diff` + `flash` review subagent, mark ticket done, and run `agent_check.py close-story`.

## Verification

### AD-17 Test Delta
| Layer | Status | Targets | Rationale |
| --- | --- | --- | --- |
| L1a | Extend | `apps/web/src/components/shellPresets.ts`, `packages/ui/src/primitives/FourZoneShellTypes.ts` | Pure label/routing mapping checks and icon maps verified via Vitest. |
| L1b | Extend | `packages/ui/src/__tests__/story-33-1-contextual-shell-and-drawer.test.tsx`, `apps/web/src/__tests__/direction-c-shell-mobile-companion-and-dynamic-help.test.tsx`, `apps/web/src/__tests__/shell-day0-and-f5-navigation.test.tsx` | jsdom tests cover `E01-REQ-06a/b` (inline collapse, `64px` switcher/plus/dots, FR/EN labels) and `E01-REQ-07` (`SidebarAccountPopover`, zero demo role switcher). |
| L2 | N/A | None | No backend API, SQLAlchemy schema, or worker changes. |
| L3 | N/A | None | No HTTP contract or OpenAPI client changes; existing routes reused until `S4.1`/`S5.2`. |
| L4 | N/A | None | No LLM, prompt, or cassette behavior touched. |
| Security | N/A | None | No auth, RBAC, or secret-handling logic changed; `SidebarAccountPopover` and `admin` gating preserved and asserted in L1b. |
| L5 | N/A | None | Playwright Shell E2E baseline/post-epic gate (`00, 11, 23, 29, 30`) executes at Epic 1 close (`S1.4`/`INV-7`); no new route or E2E selector added in S1.3. |
