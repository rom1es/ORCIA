---
type: epic
title: "@orcia/ui Foundation and Shell/Chrome Alignment"
parent: "initiative-orcia-ds-ui-alignment"
covers: [CAP-1]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-6, INV-7]
sources:
  - .agents/skills/orcia-ds-bridge/SKILL.md
  - packages/ui/src/index.ts
  - packages/ui/src/primitives/OrciaPageHeader.tsx
  - packages/ui/src/primitives/FourZoneDirectionCShell.tsx
  - apps/web/src/components/ShellContainer.tsx
companions: []
after: []
refined: true
risk: medium
status: done
---

# @orcia/ui Foundation and Shell/Chrome Alignment

## Description

This epic builds the shared `@orcia/ui` foundation and shell chrome required by all downstream screens, promoting `OrciaIntegratedPageHeader`, `OrciaToastContainer`, dark-mode/scrollbar tokens, and missing `OrciaIcon` glyphs, enabling an opt-in edge-to-edge `<main>` layout, aligning Sidebar, TopBar, `CreateWorkspaceModal`, and Command Palette Speed 1 against `ORCIA-DS@42855a5`, and adding perennial SHA-256 drift guardrails plus `AI_STUDIO_RULES.md` export (`S1.6`).

## Outcome

Every subsequent epic mounts flush integrated headers, global toasts, and consistent Sidebar/TopBar navigation on top of `@orcia/ui` without raw colors, `lucide-react`, or lost ORCIA auth/RBAC/SSE capabilities.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | `@orcia/ui` Foundation & Shell/Chrome Alignment | Floating `OrciaPageHeader`, `p-6` `<main>`, missing header/toast primitives, literal `O` brand mark, no quick theme toggle | Promoted primitives, opt-in edge-to-edge `<main>`, aligned Sidebar/TopBar, `RgaaModalDialog` on `CreateWorkspaceModal`, Speed 1 `⌘K` | Zero `lucide-react`, zero raw hex, `--ds-only --dry-run` verified, perennial drift guardrails (`S1.6`), all Shell E2E green | Promoted primitives synced to `ORCIA-DS` post-merge and dark/light parity verified | Unit tests, `agent_check.py static`, Playwright `00, 11, 23, 29, 30` | `S1.1`–`S1.6` |

## Invariants

- **INV-1 — Source-of-Truth & No Copy-Paste Rule:** Engineers shall adapt existing `ORCIA` components and hooks JSX/layout toward `ORCIA-DS@42855a5` and shall never copy-paste `ORCIA-DS` views to rewire logic.
- **INV-2 — Design System & Zero Unapproved Dependencies (`AD-22` / `R-CORE-06`):** Production UI shall contain zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, zero `lucide-react` imports (100% `<OrciaIcon />`), exclusive `--color-human-led-violet` on `HumanLedAnchorCard`, and zero unapproved dependencies.
- **INV-3 — Bilingual i18n & English Docs:** Production UI shall externalize all user-facing strings into `apps/web/src/i18n/locales/{fr,en}.ts`, and tracked Markdown docs shall pass `check_markdown_english.py`.
- **INV-4 — Route, TestID, Governance & RGAA 4.1 Continuity:** This epic shall preserve all 9 ORCIA-exclusive routes, existing E2E `data-testid`s, RGAA 4.1 controls, real `SidebarAccountPopover`, RBAC, `readOnlyObserver`, Day-0 tooltips, and `FourZoneNotificationsDrawer`.
- **INV-5 — File Hygiene & Story Scope (`R-CORE-11`):** Every created or modified file shall stay `<= 400` lines and every story shall stay within `<= 15` touched files.
- **INV-6 — Long-Term SSOT Convergence & `ORCIA-DS` Immutability:** During `S1.1`, run `export_aistudio_starter.mjs --ds-only --dry-run` only; apply `--ds-only` to `../ORCIA-DS` (and purge promoted `proposals/`) only after Epic 1 merges into `main`.
- **INV-7 — Incremental Merge & E2E Baseline/Post-Epic Gate:** Verify Playwright specs `00, 11, 23, 29, 30` green before starting, pass `agent_check.py gate --profile pre-merge` and those specs after completion, and merge to `main` before starting Epics 2–4.

## Requirements

- **E01-REQ-01 — Integrated Header Primitive:** `packages/ui` shall export `OrciaIntegratedPageHeader` supporting `compact`, `tabs`, `scopeBar`, `alertSlot`, `testId`, `titleTestId`, and `subtitleTestId`.
- **E01-REQ-02 — Global Toast Primitive:** `packages/ui` shall export `OrciaToastContainer` rendering up to 3 dismissible alerts with `aria-live="polite"` and auto-dismiss timing.
- **E01-REQ-03 — Dark Tokens & Icon Glyphs:** `packages/ui` shall add `ORCIA-DS` dark-mode derived tints, scrollbar tokens, and `slidersHorizontal`, `cornerDownLeft`, and `menu` glyphs to `iconRegistry.ts`.
- **E01-REQ-04 — Dry-Run DS Export Registration:** `S1.1` shall register promoted primitives in `export_aistudio_starter.mjs` and pass `--ds-only --dry-run` without mutating `../ORCIA-DS`.
- **E01-REQ-05 — Edge-to-Edge Shell Main Contract:** `FourZoneDirectionCShell` shall support an opt-in full-width `<main>` mode while preserving default padding for unmigrated routes.
- **E01-REQ-06 — Contextual Sidebar Alignment:** `FourZoneSidebarRail` and mode panels shall align Space-mode inline collapse, 64px collapsed controls, `Mon Glossaire`, `Processus`, and `Mon Travail` labels.
- **E01-REQ-07 — Sidebar Account Guard:** IF a contributor opens the sidebar footer, THEN the shell shall render `SidebarAccountPopover` and never render a demo role switcher.
- **E01-REQ-08 — TopBar Alignment & Theme Toggle:** `FourZoneTopHeaderSection` shall render SVG `brandLogo`, `text-sm` breadcrumbs, deduplicated `⌘K` trigger, `OrciaButton` Help toggle, and backend-persisted theme toggle.
- **E01-REQ-09 — Notifications Continuity:** `FourZoneTopHeaderSection` shall preserve `FourZoneNotificationsDrawer` with SSE updates, claim/release actions, and `/activity` link.
- **E01-REQ-10 — RGAA Create Space Modal:** `CreateWorkspaceModal` shall use `RgaaModalDialog` unsaved-changes guard while preserving auto-slug, 0-team alert, RFC 9457 errors, and anti-password-manager attributes.
- **E01-REQ-11 — Enriched Speed 1 Command Palette:** `ShellFederatedSearchModal` shall use `OrciaDialog` styling and add Platform, Agent, Process, and Studio Speed 1 shortcuts while preserving Speed 2 `searchFederated`.
- **E01-REQ-12 (OKR-1) — Pre/Post Epic E2E Verification:** WHEN Epic 1 finishes, `agent_check.py gate --profile pre-merge` and Playwright specs `00, 11, 23, 29, 30` shall record passing results before merging to `main`.
- **E01-REQ-13 — Manifest & AI Studio Rules Export:** WHEN `export_aistudio_starter.mjs --ds-only --out <dir>` runs without `--dry-run`, the exporter shall write `<dir>/src/design-system/.sync-manifest.json` (`orciaCommit` plus SHA-256 per mirrored file) and English `<dir>/AI_STUDIO_RULES.md`.
- **E01-REQ-14 — Deterministic Drift Checker CLI:** New `scripts/check_ds_drift.mjs --ds-dir <dir>` (`<= 250` lines, zero external deps) shall exit `0` (`CLEAN`) when mirrored files match manifest and `packages/ui/src/`, exit `1` (`DRIFT_DETECTED`) on tampered/missing/untracked/stale files or pending proposals under `--strict-proposals`, and support `--write-manifest` and `--json`.
- **E01-REQ-15 — Hermetic Temp-Dir Tests & Sync Workflow Doc:** New `scripts/__tests__/check_ds_drift.test.mjs` shall test clean, tampered, stale, `--strict-proposals`, and `--json` cases in temporary directories without mutating `../ORCIA-DS`, and new `docs/design-system/orcia-ds-sync-workflow.md` shall document the 4-step sync workflow in English.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1.1** | Promote `OrciaIntegratedPageHeader`, `OrciaToastContainer`, dark tokens & icons | `E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04` | `INV-1, INV-2, INV-3, INV-5, INV-6` | `OKR-1` |
| **S1.2** | Adapt `FourZoneDirectionCShell` full-width `<main>` & mount Toast provider | `E01-REQ-05` | `INV-1, INV-2, INV-4, INV-5` | `OKR-1` |
| **S1.3** | Align contextual Sidebar layout, collapsed controls & navigation labels | `E01-REQ-06, E01-REQ-07` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-1` |
| **S1.4** | Align TopBar brand mark, quick Theme toggle, `⌘K` trigger & Help button | `E01-REQ-08, E01-REQ-09, E01-REQ-12` | `INV-1, INV-2, INV-3, INV-4, INV-5, INV-7` | `OKR-1` |
| **S1.5** | Upgrade `CreateWorkspaceModal` to `RgaaModalDialog` & enrich `⌘K` Speed 1 | `E01-REQ-10, E01-REQ-11` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-1` |
| **S1.6** | Establish perennial `ORCIA` to `ORCIA-DS` sync & drift guardrails | `E01-REQ-13, E01-REQ-14, E01-REQ-15` | `INV-2, INV-3, INV-5, INV-6` | `OKR-1` |

## Done when

- Baseline Playwright specs `00, 11, 23, 29, 30` were recorded green before `S1.1`, and pass again after `S1.6` (`INV-7`, `OKR-1`).
- `OrciaIntegratedPageHeader`, `OrciaToastContainer`, dark CSS tokens, and new `OrciaIcon` glyphs pass unit tests and `--ds-only --dry-run` (`E01-REQ-01`..`04`).
- Perennial drift guardrails (`check_ds_drift.mjs`, `.sync-manifest.json`, `AI_STUDIO_RULES.md`, temp-dir unit tests, and workflow doc) pass without mutating `../ORCIA-DS` prior to merge (`E01-REQ-13`..`15`, `INV-6`).
- Shell supports opt-in edge-to-edge layout without breaking `/login`, `/bootstrap`, `/profile`, `/showcase`, or `/wizards` (`INV-4`).
- Zero `lucide-react` imports, zero raw hex/`rgba()`/`text-white`, and zero demo role switcher exist (`INV-2`, `INV-4`).
- `agent_check.py gate --profile pre-merge` passes and Epic 1 merges to `main` before Epics 2–4 start (`INV-7`); post-merge `--ds-only` sync updates `../ORCIA-DS` (`INV-6`).

## Boundaries

- Non-goal: Do not migrate Space, Assistant, Platform, or Process screens in this epic.
- Non-goal: Do not remove legacy `packages/ui/src/shell/*` exports tested by `shell.test.tsx`.
- Touch point: `apps/web/src/components/ShellContainer.tsx` — mounts `OrciaToastContainer` and new opt-in shell flags.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/initiative-orcia-ds-ui-alignment.md`
- bridge — `.agents/skills/orcia-ds-bridge/SKILL.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [index.css](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/index.css), [OrciaIntegratedPageHeader.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/proposals/primitives/OrciaIntegratedPageHeader.tsx), [Sidebar.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/Sidebar.tsx), [TopBar.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/TopBar.tsx), [CommandPalette.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/CommandPalette.tsx), [HelpDrawer.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/HelpDrawer.tsx), [NewSpaceModal.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/NewSpaceModal.tsx), [Toast.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/Toast.tsx)

## Notes

- Assumption: `ORCIA-DS` Google Fonts links in `index.html` are not copied to `apps/web/index.html` to preserve offline/sovereign rendering.
- Decision: 2026-12-20 — `FourZoneHelpAsideColumn` keeps live `resolveContextualHelp` backend resolution; only drawer card polish aligns with `HelpDrawer.tsx`.
