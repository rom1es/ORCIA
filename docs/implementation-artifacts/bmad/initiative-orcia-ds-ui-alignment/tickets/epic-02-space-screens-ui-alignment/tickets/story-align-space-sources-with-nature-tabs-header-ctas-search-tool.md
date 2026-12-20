---
id: 3
type: story
title: "Align Space Sources with Nature Tabs Header CTAs Search Toolbar and Icon Row Actions"
parent: epic-02-space-screens-ui-alignment
covers: [E02-REQ-05, E02-REQ-06]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/routes/SpaceSecondaryRouteViews.tsx, apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx, apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx, apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx, apps/web/src/features/workspaces/sources/WorkspaceSourcesColdStartBanner.tsx, apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: high
---

# Align Space Sources with Nature Tabs Header CTAs Search Toolbar and Icon Row Actions

## Description

Moves refresh and attach CTAs plus counted nature tabs into `OrciaIntegratedPageHeader` on `SpaceSourcesRouteView`, adds a search toolbar, replaces hardcoded `rgba()` banner styling with design tokens, and converts table row actions to `32x32` icon buttons while keeping `WorkspaceSourceAttachModal` completely intact.

## Requirements

- **E02-REQ-05 — Space Sources Alignment:** `SpaceSourcesRouteView` and `WorkspaceSourcesMasterTable` shall lift refresh/attach CTAs and nature tabs into `OrciaIntegratedPageHeader`, add search, replace `rgba()` banner styles, and use icon row actions.
- **E02-REQ-06 — Space Sources Attach Guard:** `WorkspaceSourceAttachModal` shall retain embedding guard, Git URI checks, SSH deploy key generation, `Probe Git`, webhook HMAC guidance, GitNexus switch, `INV-4` health, and referent renewal.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `WorkspaceSourceAttachModal` fields/validations, `openUserSettingsModalAtTab("PASSTHROUGH_SOURCES")`, or `PluginRuntimeTierBadges`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-05 | Click nature tabs, type search query, inspect cold-start banner | Filters rows with live counts; zero `rgba()` literals in banner CSS | Vitest |
| E02-REQ-06 | Open attach modal and toggle GitNexus switch on row | Embedding guard, SSH deploy key, webhook HMAC, and lead-gated switch work | Vitest |

Verify: Unit tests verify nature tab counts, search filtering, zero `rgba()` in `WorkspaceSourcesColdStartBanner`, and full preservation of SSH deploy keys, `Probe Git`, webhook HMAC guidance, and GitNexus switch.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-02-space-screens-ui-alignment/epic-02-space-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [SpaceSecondaryViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/SpaceSecondaryViews.tsx) (`SourcesView`)
