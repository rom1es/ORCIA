---
id: 6
type: story
title: "Align Space Glossary with Tabbed L4 Table Cascade L1-L4 DNA Governance and Edit Dialog"
parent: epic-02-space-screens-ui-alignment
covers: [E02-REQ-09]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/routes/SpaceSecondaryRouteViews.tsx, apps/web/src/features/workspaces/WorkspaceGlossaryAndOntologyTab.tsx, apps/web/src/features/workspaces/WorkspaceGlossaryCascadeGrid.tsx, packages/ui/src/primitives/DnaStarlarkCompilerAndGlossaryLifecycleView.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: medium
---

# Align Space Glossary with Tabbed L4 Table Cascade L1-L4 DNA Governance and Edit Dialog

## Description

Aligns `SpaceGlossaryRouteView` and `WorkspaceGlossaryAndOntologyTab` with `OrciaIntegratedPageHeader`, a Platform Glossary navigation CTA, `Termes L4` / `Cascade L1-L4` / `Validation & Règles DNA` tabs, quick-add bar, search toolbar, and `OrciaDialog` term editor while preserving full L1–L4 cascade, 6-profile translations, Starlark compilation, Top-3 batch promote, and FIFO `/15` conflict queue.

## Requirements

- **E02-REQ-09 — Space Glossary Alignment:** `SpaceGlossaryRouteView` and `WorkspaceGlossaryAndOntologyTab` shall render `OrciaIntegratedPageHeader` with Platform Glossary link, `Termes L4`/`Cascade L1-L4`/`Validation & Règles DNA` tabs, quick-add bar, search, edit dialog, and Starlark/Top-3/FIFO governance.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `writableLevels`/`writableScopes` RBAC checks, personal-space L3 omission, or 6-profile ontology translation payload.
- Planned new file: `packages/ui/src/primitives/GlossaryTermEditDialog.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-09a | Switch across L4, Cascade, and DNA tabs; search terms | Filters L4 table, shows L1–L4 cascade, keeps Starlark and FIFO `/15` controls | Vitest |
| E02-REQ-09b | Click Edit icon on an L4 term and submit | Opens `OrciaDialog` and invokes `upsertOntologyConceptToApi` with 6 profiles | Vitest |

Verify: Unit tests verify tabbed L4/Cascade/DNA views, search, term edit dialog, promotion affordances, 6-profile payload preservation, and intact `DnaStarlarkCompilerAndGlossaryLifecycleView`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-02-space-screens-ui-alignment/epic-02-space-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [SpaceSecondaryViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/SpaceSecondaryViews.tsx) (`GlossaryView`)
