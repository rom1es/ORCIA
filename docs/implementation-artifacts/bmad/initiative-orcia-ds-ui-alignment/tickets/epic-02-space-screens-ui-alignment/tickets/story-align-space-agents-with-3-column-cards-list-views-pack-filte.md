---
id: 2
type: story
title: "Align Space Agents with 3-Column Cards-List Views Pack Filter and Streamlined Cards"
parent: epic-02-space-screens-ui-alignment
covers: [E02-REQ-03, E02-REQ-04]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/features/catalog/index.tsx, packages/ui/src/components/AgentsAndSkillsManagerView.tsx, packages/ui/src/components/AgentsAndSkillsHeaderAndToolbar.tsx, packages/ui/src/components/AgentStudioCardItem.tsx, packages/ui/src/components/WorkspaceAssistantPinnedCard.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: medium
---

# Align Space Agents with 3-Column Cards-List Views Pack Filter and Streamlined Cards

## Description

Aligns `AgentsAndSkillsManagerView` to `OrciaIntegratedPageHeader` (retaining `Agents`/`Compétences`/`Connexions` tabs and `Gérer les packs`), adds pack filters, search, and a 3-column `Cartes`/`Liste` toggle, and streamlines card bodies while preserving the 6-block governance modal and reflexive test bench.

## Requirements

- **E02-REQ-03 — Space Agents Alignment:** `AgentsAndSkillsManagerView` shall render `OrciaIntegratedPageHeader` retaining `Agents`/`Compétences`/`Connexions` tabs plus `Gérer les packs`, pack filter pills, search, and 3-column `Cartes`/`Liste` toggle.
- **E02-REQ-04 — Space Agents Functional Continuity:** `CatalogFeaturePanel` shall preserve `@assistant` pinned card, 6-block `AgentDetailAndSandboxModal`, `DRAFT`/`ACTIVE` lifecycle, `PACK` read-only protection, and `AgentTestBenchSection`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `Skills` CRUD tab, `Connexions` MCP exposure card, `EntityUnlinkConfirmDialog`, or `writeAssistantPrefillPrompt` routing.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-03 | Filter by pack, search, toggle `Cartes`/`Liste` | Renders 3-column card grid or compact table matching active filters | Vitest |
| E02-REQ-04 | Open `PACK` agent modal and run sandbox test | Preserves read-only duplicate flow, 6-block config, and live test trace | Vitest |

Verify: Unit tests verify Cards/List toggle, pack filtering, intact `@assistant` pinned card, `DRAFT`/`ACTIVE` lifecycle, `PACK` read-only protection, and `AgentTestBenchSection`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-02-space-screens-ui-alignment/epic-02-space-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [AgentsView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/AgentsView.tsx)
