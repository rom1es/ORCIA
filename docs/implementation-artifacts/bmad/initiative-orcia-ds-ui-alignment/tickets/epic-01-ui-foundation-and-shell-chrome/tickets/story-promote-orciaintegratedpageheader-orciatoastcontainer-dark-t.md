---
id: 1
type: story
title: "Promote OrciaIntegratedPageHeader OrciaToastContainer Dark Tokens and Missing Icons"
parent: epic-01-ui-foundation-and-shell-chrome
covers: [E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-3, INV-5, INV-6]
context: [packages/ui/src/primitives/OrciaPageHeader.tsx, packages/ui/src/styles/tokens-dark.css, packages/ui/src/styles/tokens-shell.css, packages/ui/src/components/icons/iconRegistry.ts, packages/ui/src/components/icons/iconSvgPaths.ts, packages/ui/src/index.ts, scripts/export_aistudio_starter.mjs, scripts/aistudio_starter_lib/starterApp.mjs, scripts/aistudio_starter_lib/designDoc.mjs]
after: []
refined: true
hitl: false
risk: medium
---

# Promote OrciaIntegratedPageHeader OrciaToastContainer Dark Tokens and Missing Icons

## Description

Promotes `OrciaIntegratedPageHeader` and `OrciaToastContainer` into `packages/ui/src/primitives/`, ports `ORCIA-DS` dark-mode derived tints, scrollbar tokens, and missing `OrciaIcon` glyphs (`slidersHorizontal`, `cornerDownLeft`, `menu`), registers them in the DS exporter, and verifies `--ds-only --dry-run` without mutating `../ORCIA-DS`.

## Requirements

- **E01-REQ-01 — Integrated Header Primitive:** `packages/ui` shall export `OrciaIntegratedPageHeader` supporting `compact`, `tabs`, `scopeBar`, `alertSlot`, `testId`, `titleTestId`, and `subtitleTestId`.
- **E01-REQ-02 — Global Toast Primitive:** `packages/ui` shall export `OrciaToastContainer` rendering up to 3 dismissible alerts with `aria-live="polite"` and auto-dismiss timing.
- **E01-REQ-03 — Dark Tokens & Icon Glyphs:** `packages/ui` shall add `ORCIA-DS` dark-mode derived tints, scrollbar tokens, and `slidersHorizontal`, `cornerDownLeft`, and `menu` glyphs to `iconRegistry.ts`.
- **E01-REQ-04 — Dry-Run DS Export Registration:** `S1.1` shall register promoted primitives in `export_aistudio_starter.mjs` and pass `--ds-only --dry-run` without mutating `../ORCIA-DS`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-5`, `INV-6`.
- Must not change: Existing `OrciaPageHeader` behavior or `ORCIA-DS` repository contents before Epic 1 merges into `main`.
- Planned new files: `packages/ui/src/primitives/OrciaIntegratedPageHeader.tsx`, `packages/ui/src/primitives/OrciaToastContainer.tsx`, and targeted unit tests.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 | Render `OrciaIntegratedPageHeader` with `compact`, `tabs`, `scopeBar`, and `testId` | Renders flush `<header>` with `h1`, bottom hairline tabs, and all `data-testid`s | `packages/ui` Vitest |
| E01-REQ-02 | Pass 5 toast items to `OrciaToastContainer` | Renders at most 3 items inside `aria-live="polite"` with close buttons | `packages/ui` Vitest |
| E01-REQ-03 | Render `OrciaIcon` for `slidersHorizontal`, `cornerDownLeft`, `menu` and inspect CSS | Renders monochrome SVG paths; zero raw hex outside `packages/ui/src/styles/` | `packages/ui` Vitest |
| E01-REQ-04 | Run `node scripts/export_aistudio_starter.mjs --ds-only --dry-run --out ../ORCIA-DS` | Exits `0` listing new primitives; `git -C ../ORCIA-DS status --short` stays empty | CLI check |

Verify: Unit tests confirm header/toast rendering, dark tokens contain zero raw hex, `iconRegistry.ts` includes the new glyphs, and `--ds-only --dry-run` passes without mutating `../ORCIA-DS`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-01-ui-foundation-and-shell-chrome/epic-01-ui-foundation-and-shell-chrome.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [OrciaIntegratedPageHeader.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/proposals/primitives/OrciaIntegratedPageHeader.tsx), [Toast.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/Toast.tsx), [index.css](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/index.css)
