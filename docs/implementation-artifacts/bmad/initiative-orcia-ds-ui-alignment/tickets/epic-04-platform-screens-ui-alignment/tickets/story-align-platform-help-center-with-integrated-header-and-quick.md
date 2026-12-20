---
id: 6
type: story
title: "Align Platform Help Center with Integrated Header and Quick Reference Shortcuts Cards"
parent: epic-04-platform-screens-ui-alignment
covers: [E04-REQ-08, E04-REQ-09]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-7]
context: [apps/web/src/routes/help.tsx, packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: low
---

# Align Platform Help Center with Integrated Header and Quick Reference Shortcuts Cards

## Description

Aligns `/help` onto `OrciaIntegratedPageHeader` with Help drawer toggle, `⌘K` search, and `/showcase` actions plus 2-column Quick Reference and `<kbd>` keyboard shortcuts cards while preserving `resolveContextualHelp` dynamic layered articles, then closes Epic 4 with pre-merge, site check, and E2E gates.

## Requirements

- **E04-REQ-08 — Help Center Alignment:** `Help Center` (`/help`) shall adopt `OrciaIntegratedPageHeader` with Help drawer, `⌘K`, and `/showcase` CTAs plus 2-column Quick Reference and `<kbd>` shortcuts cards while preserving `resolveContextualHelp`.
- **E04-REQ-09 (OKR-4) — Pre/Post Epic E2E Verification:** WHEN Epic 4 finishes, `agent_check.py gate --profile pre-merge`, `pnpm site:check`, and Playwright specs `07, 11, 14, 15, 16, 21, 23, 29, 31` shall record passing results before merging to `main`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`, `INV-7`.
- Must not change: `apiClient.resolveContextualHelp`, admin Redis cache metadata, rollback controls, or `/showcase` banner link.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-08 | Render `/help` and trigger drawer and `⌘K` CTAs | Displays 2-column shortcuts/reference cards above dynamic layered help article | Vitest |
| E04-REQ-09 | Run `gate --profile pre-merge`, `pnpm site:check`, and Playwright specs | All gates pass before Epic 4 merges into `main` | Gate + E2E |

Verify: Unit tests verify header actions, Quick Reference cards, intact `resolveContextualHelp`, and Epic 4 passes `gate --profile pre-merge`, `pnpm site:check`, plus Playwright specs `07, 11, 14, 15, 16, 21, 23, 29, 31`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/epic-04-platform-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [PlatformViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/PlatformViews.tsx) (`HelpPlatformView`)
