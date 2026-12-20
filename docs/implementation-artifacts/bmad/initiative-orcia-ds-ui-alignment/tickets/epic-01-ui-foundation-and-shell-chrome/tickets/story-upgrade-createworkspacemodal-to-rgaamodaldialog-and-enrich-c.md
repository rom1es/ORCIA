---
id: 5
type: story
title: "Upgrade CreateWorkspaceModal to RgaaModalDialog and Enrich Command Palette Speed 1"
parent: epic-01-ui-foundation-and-shell-chrome
covers: [E01-REQ-10, E01-REQ-11]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/features/workspaces/CreateWorkspaceModal.tsx, apps/web/src/components/ShellFederatedSearchModal.tsx, packages/ui/src/primitives/TopHeaderSearchCommand.tsx, packages/ui/src/components/RgaaModalDialog.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1, 2]
refined: true
hitl: false
risk: medium
---

# Upgrade CreateWorkspaceModal to RgaaModalDialog and Enrich Command Palette Speed 1

## Description

Migrates `CreateWorkspaceModal` to `RgaaModalDialog` with unsaved-changes guard while keeping auto-slug, 0-team alert, RFC 9457 error banners, and anti-password-manager attributes, and wraps `ShellFederatedSearchModal` in `OrciaDialog` styling with Platform, Agent, Process, and Studio Speed 1 shortcuts alongside Speed 2 semantic search.

## Requirements

- **E01-REQ-10 — RGAA Create Space Modal:** `CreateWorkspaceModal` shall use `RgaaModalDialog` unsaved-changes guard while preserving auto-slug, 0-team alert, RFC 9457 errors, and anti-password-manager attributes.
- **E01-REQ-11 — Enriched Speed 1 Command Palette:** `ShellFederatedSearchModal` shall use `OrciaDialog` styling and add Platform, Agent, Process, and Studio Speed 1 shortcuts while preserving Speed 2 `searchFederated`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `Tab` scope cycling (`SCREEN`/`WORKSPACE`/`ALL_WORKSPACES`), `⌘↵` preview, or Assistant prefill handoff.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-10 | Type space name in `CreateWorkspaceModal`, then press `Escape` | Triggers RGAA unsaved-changes confirmation instead of silently closing | Vitest |
| E01-REQ-11 | Open `⌘K` and query a Platform route or Studio shortcut | Shows Speed 1 quick-jump above live Speed 2 `searchFederated` results | Vitest |

Verify: Unit tests confirm RGAA unsaved-changes guard on dirty space modal and verify Speed 1 quick-jumps coexist with Speed 2 `searchFederated`, `Tab` scopes, and `⌘↵` preview.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-01-ui-foundation-and-shell-chrome/epic-01-ui-foundation-and-shell-chrome.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [NewSpaceModal.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/NewSpaceModal.tsx), [CommandPalette.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/CommandPalette.tsx)
