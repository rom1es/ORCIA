---
type: epic
title: "Mes Processus, Execution Detail, and 2D Workflow Studio"
parent: "initiative-orcia-ds-ui-alignment"
covers: [CAP-5]
okrs: [OKR-5]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-6, INV-7]
sources:
  - apps/web/src/features/processes/ProcessesHubPage.tsx
  - apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx
  - apps/web/src/features/processes/execution/ProcessRunFocusReviewPage.tsx
  - apps/web/src/routes/SpaceRoutesTree.tsx
  - docs/architecture/ARCHITECTURE-SPINE.md
companions: []
after:
  - epic-01-ui-foundation-and-shell-chrome
  - epic-02-space-screens-ui-alignment
  - epic-03-mon-assistant-ui-alignment
  - epic-04-platform-screens-ui-alignment
refined: true
risk: high
---

# Mes Processus, Execution Detail, and 2D Workflow Studio

## Description

This final epic resolves the largest architectural delta between `ORCIA-DS@42855a5` and `ORCIA`: first defining a lossless bidirectional schema bridge ADR (`S5.1`), then promoting `WorkflowPortAnchor` and adding `/spaces/$workspaceId/process-studio` (`S5.2`), delivering a strictly modular `<= 400`-line 2D `WorkflowCanvas` bridged to the 5-block studio (`S5.3`), aligning `ProcessesHubPage` with `LaunchProcessModal` and `CancelProcessModal` (`S5.4`), and building a hybrid Execution Detail view combining the 2D execution graph monitor with HITL deliverable review (`S5.5`).

## Outcome

Teams design, launch, monitor, cancel, and review processes through `ORCIA-DS`'s visual 2D graph, catalog tables, and launch/cancel modals while keeping full fidelity on `WorkflowDefinitionV2Item`, Autonomy Contracts, Triggers, DBOS HITL signals, Reasoning Rail, and VSM deep-links.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-5 | `Mes Processus`, Execution Detail & 2D Workflow Studio | No `/spaces/$workspaceId/process-studio`, 5-block form only, deliverable-only run detail, no Launch/Cancel modals | ADR spike signed off, `WorkflowPortAnchor` promoted, studio catalog route added, modular 2D canvas bridged to 5 blocks, hybrid run detail, Launch & Cancel modals | Every studio/canvas file `<= 400` lines, Autonomy Contract/Triggers/DBOS HITL/Reasoning Rail preserved | Post-merge `--ds-only` sync executed and all workflow E2E specs green | ADR review, unit tests, `agent_check.py static`, `pnpm site:check`, Playwright `11, 12, 19, 29, 30` | `S5.1`–`S5.5` |

## Invariants

- **INV-1 — Source-of-Truth & No Copy-Paste Rule:** Engineers shall adapt existing `ORCIA` process hooks and studio components via the `S5.1` adapter and shall never copy-paste `WorkflowCanvas.tsx` (1983 L) or `WorkflowInspector.tsx` (1269 L).
- **INV-2 — Design System & Zero Unapproved Dependencies (`AD-22` / `R-CORE-06`):** Production UI shall contain zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`, zero `lucide-react` imports, and zero unapproved dependencies.
- **INV-3 — Bilingual i18n & English Docs:** Production UI shall externalize all user-facing strings into `apps/web/src/i18n/locales/{fr,en}.ts`, and ADR/Markdown docs shall pass `check_markdown_english.py`.
- **INV-4 — Route, TestID, Governance & RGAA 4.1 Continuity:** Preserve `/processes/vsm/$vsmId`, `/processes/studio/$workflowId`, `/processes/runs/$runId`, `ProcessDeepLinkGuardView`, `AutonomyContractModal`, `WorkflowTriggersModal`, `StudioCopilotSidebar`, `InteractiveRunDrawer`, DBOS HITL signals, `AgentExecutionTrace`, and `SourceLineInspectorDrawer`.
- **INV-5 — File Hygiene & Story Scope (`R-CORE-11`):** Every created or modified file shall stay `<= 400` lines (split 2D canvas and inspector by subdomain) and every story shall stay within `<= 15` touched files.
- **INV-6 — Long-Term SSOT Convergence & `ORCIA-DS` Immutability:** During `S5.2`, run `export_aistudio_starter.mjs --ds-only --dry-run` only; execute `--ds-only` on `../ORCIA-DS` (and purge promoted `proposals/`) only after Epic 5 merges into `main`.
- **INV-7 — Incremental Merge & E2E Baseline/Post-Epic Gate:** Verify Playwright specs `11, 12, 19, 29, 30` green before `S5.1`, pass `agent_check.py gate --profile pre-merge` and those specs after `S5.5`, and merge to `main`.

## Requirements

- **E05-REQ-01 — Bidirectional Schema Bridge ADR:** Spike `S5.1` shall record an approved ADR mapping `WorkflowDefinitionV2Item` (5 blocks) <-> 2D graph nodes/edges, `(x, y)` and launch-metadata persistence, DBOS run-cancel backend contract, and `<= 400`-line module decomposition.
- **E05-REQ-02 — Promote `WorkflowPortAnchor` & Studio Catalog Route:** `packages/ui` shall export `WorkflowPortAnchor` (`--ds-only --dry-run` passing), and `SpaceRoutesTree.tsx` shall add `/spaces/$workspaceId/process-studio` with `Publiés`/`Brouillons`/`Désactivés` catalog tabs while keeping `/processes/studio/$workflowId`.
- **E05-REQ-03 — Modular 2D Canvas & Inspector Bridge:** The Studio editor shall render a modular (`<= 400` L/file) 2D `WorkflowCanvas` (6 brick kinds, bounded `Zone d'essai` 1..10, Bezier edges, `WorkflowPortAnchor`, cycle prevention, `loop_limit` publish guard) plus `WorkflowInspector` and `WorkflowHistoryView` bridged to 5-Block/Spec JSON/What-If modes.
- **E05-REQ-04 — Studio Governance Continuity:** The Studio editor shall preserve `AutonomyContractModal`, `WorkflowTriggersModal` (5 trigger types and circuit breakers), `StudioCopilotSidebar`, dual-mode orchestration (`deterministic_dbos`/`non_deterministic`), and `InteractiveRunDrawer`.
- **E05-REQ-05 — Processes Hub Alignment & Modals:** `ProcessesHubPage` shall adopt `OrciaIntegratedPageHeader` with `Configurer` CTA, `En cours`/`Terminés`/`Publiés`/`VSM` tabs, search plus `OrciaSearchableSelect` toolbar, dense tables with frozen `vN` and progress bars, `LaunchProcessModal`, and `CancelProcessModal` (`ANNULER`).
- **E05-REQ-06 — Processes Hub Functional Continuity:** `ProcessesHubPage` shall preserve `CreateProcessFormDialog`, `AutonomousRunsSupervisionPanel`, VSM navigation, active-pack scoping, `PackSlotUnboundInlineAlert`, and guarded deletion.
- **E05-REQ-07 — Hybrid Execution Detail View:** `ProcessRunFocusReviewPage` shall combine the DS execution header (frozen `vN`, due date, progress bar, icon actions) and editable launch metadata with a clean switch/split between read-only 2D execution graph monitor and HITL deliverable review (`ProcessRunActionBanner`, `ProcessRunArtifactPane`, `ProcessRunReasoningRail`, `SourceLineInspectorDrawer`).
- **E05-REQ-08 (OKR-5) — Pre/Post Epic E2E Verification:** WHEN Epic 5 finishes, `agent_check.py gate --profile pre-merge`, `pnpm site:check`, and Playwright specs `11, 12, 19, 29, 30` shall record passing results before merging to `main`.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S5.1** | Spike ADR: bidirectional schema bridge, run cancel contract & module split | `E05-REQ-01` | `INV-1, INV-3, INV-4, INV-5` | `OKR-5` |
| **S5.2** | Promote `WorkflowPortAnchor` & add `/spaces/$workspaceId/process-studio` catalog | `E05-REQ-02` | `INV-1, INV-2, INV-3, INV-4, INV-5, INV-6` | `OKR-5` |
| **S5.3** | Modular 2D `WorkflowCanvas`, Inspector & History bridged to 5-Block Studio | `E05-REQ-03, E05-REQ-04` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-5` |
| **S5.4** | Align `ProcessesHubPage` tabs, toolbar, tables, Launch & Cancel modals | `E05-REQ-05, E05-REQ-06` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-5` |
| **S5.5** | Build hybrid `ProcessRunFocusReviewPage` (2D Graph monitor + HITL review) | `E05-REQ-07, E05-REQ-08` | `INV-1, INV-2, INV-3, INV-4, INV-5, INV-7` | `OKR-5` |

## Done when

- Baseline Playwright specs `11, 12, 19, 29, 30` were verified green before `S5.1`, and pass again after `S5.5` (`INV-7`, `OKR-5`).
- `S5.1` ADR is signed off before any `S5.2`–`S5.5` code starts (`E05-REQ-01`).
- `WorkflowPortAnchor` passes `--ds-only --dry-run`, `/spaces/$workspaceId/process-studio` passes `pnpm site:check`, and `/processes/studio/$workflowId` deep-link still works (`E05-REQ-02`, `INV-4`).
- Every new canvas/inspector/history module stays `<= 400` lines with zero raw hex/`lucide-react` (`INV-2`, `INV-5`).
- `agent_check.py gate --profile pre-merge` passes and Epic 5 merges to `main`, followed by post-merge `--ds-only` sync to `../ORCIA-DS` (`INV-6`, `INV-7`).

## Boundaries

- Non-goal: Do not drop `WorkflowFiveBlocksCanvas` or replace backend DBOS/HITL endpoints with client-side simulation mocks.
- Touch point: `docs/product/capabilities.yaml` — register `/spaces/$workspaceId/process-studio` and run `pnpm site:sync && pnpm site:check`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/initiative-orcia-ds-ui-alignment.md`
- spine — `docs/architecture/ARCHITECTURE-SPINE.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [ProcessesView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/ProcessesView.tsx), [WorkflowStudioView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/WorkflowStudioView.tsx), [*](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/workflow/*), [WorkflowPortAnchor.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/proposals/primitives/WorkflowPortAnchor.tsx)
