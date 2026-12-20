---
id: 3
type: story
title: "Build Modular 2D WorkflowCanvas Inspector and History Bridged to 5-Block Studio"
parent: epic-05-processes-execution-and-2d-workflow-studio
covers: [E05-REQ-03, E05-REQ-04]
okrs: [OKR-5]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx, apps/web/src/features/processes/studio/WorkflowStudioHeaderBar.tsx, apps/web/src/features/processes/studio/StudioCopilotSidebar.tsx, apps/web/src/features/processes/studio/useStudioWorkflowController.ts, apps/web/src/features/processes/studio/useWorkflowAutonomyContract.ts, apps/web/src/features/processes/studio/useWorkflowTriggers.ts, packages/ui/src/primitives/WorkflowTriggersModal.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1, 2]
refined: true
hitl: false
risk: high
---

# Build Modular 2D WorkflowCanvas Inspector and History Bridged to 5-Block Studio

## Description

Implements a strictly modular (`<= 400` L/file) 2D `WorkflowCanvas` (6 brick kinds, bounded `Zone d'essai` 1..10, Bezier edges, `WorkflowPortAnchor`, Poka-Yoke cycle prevention, `loop_limit` publish guard), `WorkflowInspector`, and `WorkflowHistoryView` bridged via the `S5.1` adapter to the existing 5-Block, Spec JSON, and What-If Studio modes while keeping `AutonomyContractModal`, `WorkflowTriggersModal`, `StudioCopilotSidebar`, and `InteractiveRunDrawer`.

## Requirements

- **E05-REQ-03 — Modular 2D Canvas & Inspector Bridge:** The Studio editor shall render a modular (`<= 400` L/file) 2D `WorkflowCanvas` (6 brick kinds, bounded `Zone d'essai` 1..10, Bezier edges, `WorkflowPortAnchor`, cycle prevention, `loop_limit` publish guard) plus `WorkflowInspector` and `WorkflowHistoryView` bridged to 5-Block/Spec JSON/What-If modes.
- **E05-REQ-04 — Studio Governance Continuity:** The Studio editor shall preserve `AutonomyContractModal`, `WorkflowTriggersModal` (5 trigger types and circuit breakers), `StudioCopilotSidebar`, dual-mode orchestration (`deterministic_dbos`/`non_deterministic`), and `InteractiveRunDrawer`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not copy-paste monolithic `WorkflowCanvas.tsx` or `WorkflowInspector.tsx`; every new file under `studio/canvas/` stays `<= 400` lines.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E05-REQ-03a | Round-trip a V2 workflow through 2D adapter and back | Zero loss of triggers, Autonomy Contract, sub-steps, MCP, or guardrails | Vitest |
| E05-REQ-03b | Attempt publish with unwired `loop_limit` port or free cycle | Publish button blocks with explicit Poka-Yoke reason | Vitest |
| E05-REQ-04 | Open Autonomy Contract, Triggers, Copilot, and Test Run drawer | All 4 production studio panels operate without regression | Vitest |

Verify: Unit tests verify lossless round-trip mapping, cycle/loop_limit publish guard, every file `<= 400` lines, and intact `AutonomyContractModal`, `WorkflowTriggersModal`, `StudioCopilotSidebar`, and `InteractiveRunDrawer`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-05-processes-execution-and-2d-workflow-studio/epic-05-processes-execution-and-2d-workflow-studio.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [WorkflowStudioView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/WorkflowStudioView.tsx), [WorkflowCanvas.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/workflow/WorkflowCanvas.tsx), [WorkflowInspector.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/workflow/WorkflowInspector.tsx), [WorkflowHistoryView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/workflow/WorkflowHistoryView.tsx)
