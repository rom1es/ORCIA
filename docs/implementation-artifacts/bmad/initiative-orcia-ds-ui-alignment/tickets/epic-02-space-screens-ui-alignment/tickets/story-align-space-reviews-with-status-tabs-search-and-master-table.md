---
id: 7
type: story
title: "Align Space Reviews with Status Tabs Search and Master Table Fronting Adaptive Review"
parent: epic-02-space-screens-ui-alignment
covers: [E02-REQ-10, E02-REQ-11, E02-REQ-12]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-7]
context: [apps/web/src/routes/SpaceReviewsRouteView.tsx, apps/web/src/features/gates/index.tsx, apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx, apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx, packages/ui/src/primitives/ChunkValidationGuardModal.tsx, packages/ui/src/primitives/HumanLedAnchorCard.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: high
---

# Align Space Reviews with Status Tabs Search and Master Table Fronting Adaptive Review

## Description

Refactors `SpaceReviewsRouteView` and `GatesFeaturePanel` onto `OrciaIntegratedPageHeader` with `En attente`/`Traitées`/`Toutes` tabs, search toolbar, and a 5-column master table replacing the `<select>` queue dropdown to open the adaptive human review workflow, while strictly forbidding 1-click row approval on unvalidated chunks, then closes Epic 2 with pre-merge and E2E gates.

## Requirements

- **E02-REQ-10 — Space Reviews Master Table:** `SpaceReviewsRouteView` and `GatesFeaturePanel` shall render `OrciaIntegratedPageHeader` with `En attente`/`Traitées`/`Toutes` tabs, search toolbar, and 5-column master table replacing the `<select>` queue.
- **E02-REQ-11 — Anti-Rubber-Stamping Review Guard:** IF a human gate has pending chunks or uninspected hypotheses, THEN `Mes Revues` shall block 1-click row approval and require `CognitiveReviewBriefingGrid`, chunk sign-off, and `<15s` `ChunkValidationGuardModal`.
- **E02-REQ-12 (OKR-2) — Pre/Post Epic E2E Verification:** WHEN Epic 2 finishes, `agent_check.py gate --profile pre-merge` and Playwright specs `07, 11, 19, 29, 30, 31, 32, 33` shall record passing results before merging to `main`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`, `INV-7`.
- Must not change: 4-block cognitive briefing, `Alt+Up/Down` chunk navigation, staged Jira commit, `HumanLedAnchorCard` (`--color-human-led-violet`), or Upstream Challenge rewind modal.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E02-REQ-10 | Filter `En attente`/`Traitées`/`Toutes` and click a row | Renders 5-column table and opens adaptive review inspection panel | Vitest |
| E02-REQ-11 | Attempt finalize with `<15s` on `>1000` words or uninspected hypotheses | Blocks 1-click approval and opens `ChunkValidationGuardModal` | Vitest |
| E02-REQ-12 | Run `gate --profile pre-merge` and Playwright `07, 11, 19, 29, 30, 31, 32, 33` | All gates pass before Epic 2 merges into `main` | Gate + E2E |

Verify: Unit tests verify 1-click row approval stays blocked when chunks are pending or hypotheses uninspected, `<15s` guard modal triggers, and Epic 2 passes `gate --profile pre-merge` plus Playwright specs `07, 11, 19, 29, 30, 31, 32, 33`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-02-space-screens-ui-alignment/epic-02-space-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [SpaceSecondaryViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/SpaceSecondaryViews.tsx) (`ReviewsView`)
