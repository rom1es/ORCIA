---
id: 1
type: spike
title: "ADR Bidirectional Schema Bridge Between WorkflowDefinitionV2Item and 2D WorkflowCanvas"
parent: epic-05-processes-execution-and-2d-workflow-studio
covers: [E05-REQ-01]
okrs: [OKR-5]
invariants: [INV-1, INV-3, INV-4, INV-5]
context: [apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx, apps/web/src/features/processes/studio/useStudioWorkflowController.ts, apps/web/src/features/processes/execution/useInteractiveProcessRunController.ts, packages/ui/src/primitives/WorkflowTriggersModal.tsx, docs/architecture/ARCHITECTURE-SPINE.md]
after: []
refined: true
hitl: true
risk: high
---

# ADR Bidirectional Schema Bridge Between WorkflowDefinitionV2Item and 2D WorkflowCanvas

## Description

Answers the blocking architectural question before any Epic 5 UI implementation begins: how to map `WorkflowDefinitionV2Item` (5 blocks, `deterministic_dbos` / `non_deterministic`, Autonomy Contract, Triggers) losslessly to and from the 2D `WorkflowCanvas` graph (6 brick kinds, bounded `Zone d'essai` 1..10, Bezier ports), persist `(x, y)` coordinates and `LaunchProcessModal` metadata, define the DBOS run-cancel backend contract for `CancelProcessModal`, and decompose the canvas/inspector into `<= 400`-line modules. Blocks `S5.2`–`S5.5`.

## Approach

1. Inspect `WorkflowDefinitionV2Item`, `useStudioWorkflowController`, and [workflowStudio.ts](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/types/workflowStudio.ts) side by side.
2. Compare candidate persistence schemas for `(x, y)` layout coordinates and `LaunchProcessModal` structured metadata.
3. Specify the lossless bidirectional adapter contract covering all 6 brick kinds and bounded `Zone d'essai` loops.
4. Define the backend DBOS cancellation endpoint contract and error states required by `CancelProcessModal`.
5. Partition `WorkflowCanvas` (1983 L) and `WorkflowInspector` (1269 L) into `<= 400`-line subdomains.
6. Record the approved ADR under `docs/architecture/adr/` and obtain owner sign-off within a 1-session time box.

## Acceptance Criteria

1. **Candidate comparison:** Compare at least 2 persistence options for graph layout and launch metadata against API V2 compatibility.
   Verify: New comparison table created in `docs/architecture/adr/ADR-workflow-2d-schema-bridge.md`.
2. **Round-trip mapping proof:** Show lossless conversion examples from 5-block V2 JSON to 2D graph and back.
   Verify: Mapping table and edge-case checklist recorded in the ADR (covering `deterministic_dbos`, `non_deterministic`, `Zone d'essai`, MCP, skills, guardrails).
3. **DBOS cancel contract & module split:** Document the `CancelProcessModal` API contract and `<= 400`-line module tree.
   Verify: Endpoint specification and module inventory recorded in the ADR.
4. **Owner sign-off:** Confirm decision approval with the repository owner before starting `S5.2`.
   Verify: Named owner approval noted in the ADR status header and ticket `Notes`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-05-processes-execution-and-2d-workflow-studio/epic-05-processes-execution-and-2d-workflow-studio.md`
- spine — `docs/architecture/ARCHITECTURE-SPINE.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [workflowStudio.ts](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/types/workflowStudio.ts), [WorkflowCanvas.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/workflow/WorkflowCanvas.tsx), [WorkflowInspector.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/workflow/WorkflowInspector.tsx)

## Notes

- Decision gate: `S5.2`, `S5.3`, `S5.4`, and `S5.5` must not start until this ADR is signed off.
