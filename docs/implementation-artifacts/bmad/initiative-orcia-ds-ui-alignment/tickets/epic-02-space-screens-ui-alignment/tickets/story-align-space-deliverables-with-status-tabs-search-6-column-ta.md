---
id: 4
type: story
title: "Align Space Deliverables with Status Tabs Search 6-Column Table and Preview Dialog"
parent: epic-02-space-screens-ui-alignment
covers: [E02-REQ-07]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/routes/SpaceSecondaryRouteViews.tsx, packages/ui/src/primitives/WorkspaceFiveTabsDeliverablesAndMembersPanels.tsx, packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: low
---

# Align Space Deliverables with Status Tabs Search 6-Column Table and Preview Dialog

## Description

Upgrades `SpaceDeliverablesRouteView` and `DeliverablesTabPanel` to `OrciaIntegratedPageHeader` with 4 status tabs (`Tous`/`Validés`/`En revue`/`Brouillons`), search toolbar, 6-column table, and an `OrciaDialog` preview dialog while preserving sanitized CAS URIs, `@v1` tags, `HUMAN_AMENDED_EXTERNAL` sections, and existing `data-testid`s.

## Requirements

- **E02-REQ-07 — Space Deliverables Alignment:** `SpaceDeliverablesRouteView` and `DeliverablesTabPanel` shall render `OrciaIntegratedPageHeader` with 4 status tabs, search toolbar, 6-column table, and `OrciaDialog` preview while keeping sanitized CAS URIs, `@v1`, and `HUMAN_AMENDED_EXTERNAL`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `sanitizeUiDestinationUri`, `deliverablesTabSlot`, or E2E `data-testid`s (`workspace-deliverables-*`).
- Planned new file: `packages/ui/src/primitives/DeliverablePreviewDialog.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-07a | Filter status tabs and search deliverables | Updates 6-column table rows and tabular count | Vitest |
| E02-REQ-07b | Click preview icon button on a deliverable row | Opens `OrciaDialog` showing CAS URI, `@v1` tag, status badge, and preview | Vitest |
| E02-REQ-07c | Provide `rebasedChunks` | Renders `HUMAN_AMENDED_EXTERNAL` section and locked badges intact | Vitest |

Verify: Unit tests verify status filtering, search, preview modal rendering, sanitized CAS URIs, `HUMAN_AMENDED_EXTERNAL` badges, and existing `data-testid` contracts.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-02-space-screens-ui-alignment/epic-02-space-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [SpaceSecondaryViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/SpaceSecondaryViews.tsx) (`DeliverablesView`)
