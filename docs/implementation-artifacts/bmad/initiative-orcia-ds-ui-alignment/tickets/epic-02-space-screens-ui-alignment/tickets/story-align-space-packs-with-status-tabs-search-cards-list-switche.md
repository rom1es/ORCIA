---
id: 1
type: story
title: "Align Space Packs with Status Tabs Search Cards-List Switcher and Catalog Header"
parent: epic-02-space-screens-ui-alignment
covers: [E02-REQ-01, E02-REQ-02]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/routes/SpacePacksRouteView.tsx, apps/web/src/features/workspaces/WorkspacePacksTabSection.tsx, packages/ui/src/primitives/WorkspacePacksPanel.tsx, packages/ui/src/primitives/WorkspacePackCard.tsx, apps/web/src/features/shared/EmbeddedCatalogExplorerSection.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: medium
---

# Align Space Packs with Status Tabs Search Cards-List Switcher and Catalog Header

## Description

Refactors `SpacePacksRouteView` and `WorkspacePacksPanel` onto `OrciaIntegratedPageHeader` with `Tous`/`Actifs`/`Disponibles` tabs, search toolbar, `Cartes`/`Liste` switcher, and styled collapsible federated catalog header without removing priority ordering, slot binding, or 4-layer catalog overrides.

## Requirements

- **E02-REQ-01 — Space Packs Alignment:** `SpacePacksRouteView` and `WorkspacePacksPanel` shall render `OrciaIntegratedPageHeader` with `Tous`/`Actifs`/`Disponibles` tabs, search toolbar, `Cartes`/`Liste` toggle, and styled collapsible federated catalog header.
- **E02-REQ-02 — Space Packs Functional Continuity:** `WorkspacePacksTabSection` shall preserve priority reordering, `PackSlotBindingDrawer`, `PluginRuntimeTierBadges`, observer/contributor read-only modes, and 4-layer catalog overrides.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `useWorkspacePacksController` activation/deactivation, missing-slot badges, or RFC 9457 `PackSlotUnboundInlineAlert`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-01 | Switch `Tous`/`Actifs`/`Disponibles`, search, toggle `Cartes`/`Liste` | Updates filtered pack grid/table and tabular `X / Y` active counter | Vitest |
| E02-REQ-02 | Reorder active packs, open `PackSlotBindingDrawer`, expand catalog | Priority moves persist, drawer binds slots, 4-layer catalog renders intact | Vitest |

Verify: Unit tests verify status tab filtering, search, Cards/List toggle, intact `PackSlotBindingDrawer`, priority moves, read-only modes, and `PluginRuntimeTierBadges`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-02-space-screens-ui-alignment/epic-02-space-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [PacksView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/PacksView.tsx)
