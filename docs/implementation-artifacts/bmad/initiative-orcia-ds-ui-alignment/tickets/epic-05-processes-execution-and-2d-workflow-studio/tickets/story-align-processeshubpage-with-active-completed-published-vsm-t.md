---
id: 4
type: story
title: "Align ProcessesHubPage with Active-Completed-Published-VSM Tabs Toolbar Launch and Cancel Modals"
parent: epic-05-processes-execution-and-2d-workflow-studio
covers: [E05-REQ-05, E05-REQ-06]
okrs: [OKR-5]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/features/processes/ProcessesHubPage.tsx, apps/web/src/features/processes/useProcessesHubData.ts, apps/web/src/features/processes/ProcessCatalogCardGrid.tsx, apps/web/src/features/processes/ProcessesActiveDossiersCard.tsx, apps/web/src/features/processes/AutonomousRunsSupervisionPanel.tsx, apps/web/src/components/CreateProcessFormDialog.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1, 2]
refined: true
hitl: false
risk: high
---

# Align ProcessesHubPage with Active-Completed-Published-VSM Tabs Toolbar Launch and Cancel Modals

## Description

Aligns `ProcessesHubPage` onto `OrciaIntegratedPageHeader` with `Configurer` CTA to `process-studio`, `En cours`/`Terminés`/`Publiés`/`VSM` tabs with trailing KPI dots, search plus `OrciaSearchableSelect` toolbar, dense tables with frozen `vN` and progress bars, `LaunchProcessModal`, and `CancelProcessModal` (`ANNULER` confirmation) wired to the `S5.1` contract while preserving `CreateProcessFormDialog`, `AutonomousRunsSupervisionPanel`, VSM, and pack scoping.

## Requirements

- **E05-REQ-05 — Processes Hub Alignment & Modals:** `ProcessesHubPage` shall adopt `OrciaIntegratedPageHeader` with `Configurer` CTA, `En cours`/`Terminés`/`Publiés`/`VSM` tabs, search plus `OrciaSearchableSelect` toolbar, dense tables with frozen `vN` and progress bars, `LaunchProcessModal`, and `CancelProcessModal` (`ANNULER`).
- **E05-REQ-06 — Processes Hub Functional Continuity:** `ProcessesHubPage` shall preserve `CreateProcessFormDialog`, `AutonomousRunsSupervisionPanel`, VSM navigation, active-pack scoping, `PackSlotUnboundInlineAlert`, and guarded deletion.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `/processes/vsm/$vsmId` routing, `EntityUnlinkConfirmDialog` deletion guard, or emergency-stop autonomy controls.
- Planned new files: `ProcessCatalogTableView.tsx`, `ProcessesRunsTableView.tsx`, `LaunchProcessModal.tsx`, `CancelProcessModal.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E05-REQ-05a | Switch tabs, search, select process filter | Updates dense tables, frozen `vN` badges, and progress bars | Vitest |
| E05-REQ-05b | Open `LaunchProcessModal` with milestone after target date | Displays validation warning and prevents invalid submit | Vitest |
| E05-REQ-05c | Open `CancelProcessModal` and type `ANNULER` | Confirm button stays disabled until exact `ANNULER` match | Vitest |
| E05-REQ-06 | Render `CreateProcessFormDialog` and `AutonomousRunsSupervisionPanel` | Both production flows remain wired and functional | Vitest |

Verify: Unit tests verify tab counts, filters, `LaunchProcessModal` validation, `CancelProcessModal` confirmation guard, and intact `CreateProcessFormDialog`, `AutonomousRunsSupervisionPanel`, VSM, and pack scoping.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-05-processes-execution-and-2d-workflow-studio/epic-05-processes-execution-and-2d-workflow-studio.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [ProcessesView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/ProcessesView.tsx), [LaunchProcessModal.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/workflow/LaunchProcessModal.tsx), [CancelProcessModal.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/workflow/CancelProcessModal.tsx)
