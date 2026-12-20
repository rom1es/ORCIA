---
id: 5
type: story
title: "Build Hybrid ProcessRunFocusReviewPage Combining 2D Graph Monitor and HITL Focus Review"
parent: epic-05-processes-execution-and-2d-workflow-studio
covers: [E05-REQ-07, E05-REQ-08]
okrs: [OKR-5]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-7]
context: [apps/web/src/features/processes/execution/ProcessRunFocusReviewPage.tsx, apps/web/src/features/processes/execution/ProcessRunActionBanner.tsx, apps/web/src/features/processes/execution/ProcessRunArtifactPane.tsx, apps/web/src/features/processes/execution/ProcessRunReasoningRail.tsx, apps/web/src/features/processes/execution/ProcessRunCorrectionPopover.tsx, packages/ui/src/components/AgentExecutionTrace.tsx, packages/ui/src/components/SourceLineInspectorDrawer.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1, 3, 4]
refined: true
hitl: false
risk: high
---

# Build Hybrid ProcessRunFocusReviewPage Combining 2D Graph Monitor and HITL Focus Review

## Description

Enhances `ProcessRunFocusReviewPage` with the DS execution header (frozen `vN`, due date, progress bar, icon actions), collapsible/editable launch metadata card, and a clean switch/split between the read-only 2D execution graph monitor (step status colors + execution logs) and the HITL deliverable review (`ProcessRunActionBanner`, `ProcessRunArtifactPane`, `ProcessRunReasoningRail`, `SourceLineInspectorDrawer`), then closes Epic 5 with pre-merge, site check, and E2E gates.

## Requirements

- **E05-REQ-07 — Hybrid Execution Detail View:** `ProcessRunFocusReviewPage` shall combine the DS execution header (frozen `vN`, due date, progress bar, icon actions) and editable launch metadata with a clean switch/split between read-only 2D execution graph monitor and HITL deliverable review (`ProcessRunActionBanner`, `ProcessRunArtifactPane`, `ProcessRunReasoningRail`, `SourceLineInspectorDrawer`).
- **E05-REQ-08 (OKR-5) — Pre/Post Epic E2E Verification:** WHEN Epic 5 finishes, `agent_check.py gate --profile pre-merge`, `pnpm site:check`, and Playwright specs `11, 12, 19, 29, 30` shall record passing results before merging to `main`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`, `INV-7`.
- Must not change: DBOS HITL signal endpoints, `HumanLedAnchorCard`, S3/SHA-256 diff amend, write-preview approvals, or `SourceLineInspectorDrawer`.
- Planned new files: `ProcessRunExecutionHeader.tsx`, `ProcessRunLaunchMetadataCard.tsx`, `ProcessRunGraphMonitorPane.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E05-REQ-07a | Switch between 2D Graph monitor and HITL Review | Graph colors steps by status and shows logs; HITL pane keeps diff & trace | Vitest |
| E05-REQ-07b | Open `ProcessRunCorrectionPopover`, SLA suspend, and citation drawer | All HITL actions, return loop, and source-line drawer stay wired | Vitest |
| E05-REQ-08 | Run `gate --profile pre-merge`, `pnpm site:check`, and Playwright `11, 12, 19, 29, 30` | All gates pass before Epic 5 merges into `main` | Gate + E2E |

Verify: Unit tests verify graph/HITL switch, intact `ProcessRunActionBanner` (`HumanLedAnchorCard`, correction loop, SLA suspend), diff edit, `AgentExecutionTrace`, `SourceLineInspectorDrawer`, and Epic 5 passes `gate --profile pre-merge`, `pnpm site:check`, plus Playwright specs `11, 12, 19, 29, 30`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-05-processes-execution-and-2d-workflow-studio/epic-05-processes-execution-and-2d-workflow-studio.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [ProcessExecutionDetailView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/workflow/ProcessExecutionDetailView.tsx)
