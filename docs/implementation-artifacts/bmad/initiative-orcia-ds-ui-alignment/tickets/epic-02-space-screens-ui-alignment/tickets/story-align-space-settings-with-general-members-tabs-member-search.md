---
id: 5
type: story
title: "Align Space Settings with General-Members Tabs Member Search and 3-Column Roster Table"
parent: epic-02-space-screens-ui-alignment
covers: [E02-REQ-08]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/routes/SpaceSecondaryRouteViews.tsx, apps/web/src/features/workspaces/WorkspaceMembersAndSettingsTab.tsx, apps/web/src/features/workspaces/WorkspaceMembersInstructionsCard.tsx, apps/web/src/features/workspaces/WorkspaceDnaAndWaiversSection.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: medium
---

# Align Space Settings with General-Members Tabs Member Search and 3-Column Roster Table

## Description

Aligns `SpaceSettingsRouteView` and `WorkspaceMembersAndSettingsTab` with `OrciaIntegratedPageHeader`, semantic space-type badge (`Espace personnel` / `Espace d'équipe`), `Général`/`Membres` tabs, conditional member search toolbar, and a 3-column initials roster table while preserving visibility governance, personal FinOps exclusion notice, and debounced custom space instructions.

## Requirements

- **E02-REQ-08 — Space Settings Alignment:** `SpaceSettingsRouteView` and `WorkspaceMembersAndSettingsTab` shall render `OrciaIntegratedPageHeader` with space-type badge, `Général`/`Membres` tabs, member search, and 3-column roster table while preserving visibility mode and custom instructions.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `WorkspaceMembersInstructionsCard` API preservation, `READ_ONLY_OBSERVER` locks, `hidePacksSection` prop, or embedded `WorkspaceDnaAndWaiversSection` 5-tab compatibility.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-08a | Switch between `Général` and `Membres` tabs | Shows visibility + instructions cards on `Général`; search + 3-col table on `Membres` | Vitest |
| E02-REQ-08b | Edit custom instructions and save | Calls `updateAssistantWorkspaceSettings` preserving existing fields and shows saved badge | Vitest |

Verify: Unit tests verify tab switching, member search, personal FinOps notice, `visibilityMode` rules, debounced `WorkspaceMembersInstructionsCard` saves, and embedded 5-tab compatibility.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-02-space-screens-ui-alignment/epic-02-space-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [SpaceSecondaryViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/SpaceSecondaryViews.tsx) (`SettingsView`)
