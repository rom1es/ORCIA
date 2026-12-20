---
id: 2
type: story
title: "Promote WorkflowPortAnchor to UI Package and Add Space Process Studio Catalog Route"
parent: epic-05-processes-execution-and-2d-workflow-studio
covers: [E05-REQ-02]
okrs: [OKR-5]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5, INV-6]
context: [packages/ui/src/index.ts, scripts/export_aistudio_starter.mjs, scripts/aistudio_starter_lib/starterApp.mjs, scripts/aistudio_starter_lib/designDoc.mjs, apps/web/src/routes/SpaceRoutesTree.tsx, apps/web/src/router.tsx, docs/product/capabilities.yaml, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: [1]
refined: true
hitl: false
risk: medium
---

# Promote WorkflowPortAnchor to UI Package and Add Space Process Studio Catalog Route

## Description

Promotes `WorkflowPortAnchor` into `packages/ui/src/primitives/`, registers it in the DS exporter (verifying `--ds-only --dry-run` only), adds the `/spaces/$workspaceId/process-studio` catalog route (`Publiés`/`Brouillons`/`Désactivés` tabs, search, category filter, `Nouveau processus`), preserves `/processes/studio/$workflowId` deep-link, and syncs `capabilities.yaml` plus the showcase site.

## Requirements

- **E05-REQ-02 — Promote `WorkflowPortAnchor` & Studio Catalog Route:** `packages/ui` shall export `WorkflowPortAnchor` (`--ds-only --dry-run` passing), and `SpaceRoutesTree.tsx` shall add `/spaces/$workspaceId/process-studio` with `Publiés`/`Brouillons`/`Désactivés` catalog tabs while keeping `/processes/studio/$workflowId`.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`, `INV-6`.
- Must not change: `ProcessDeepLinkGuardView` or mutate `../ORCIA-DS` before Epic 5 merges into `main`.
- Planned new files: `packages/ui/src/primitives/WorkflowPortAnchor.tsx`, `apps/web/src/features/processes/studio/ProcessStudioCatalogPage.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E05-REQ-02a | Render `WorkflowPortAnchor` across all tones and states | Uses token-bound classes with `aria-pressed` and focus ring | `packages/ui` Vitest |
| E05-REQ-02b | Navigate to `/spaces/$ws/process-studio` and `/processes/studio/$wf` | Both catalog route and deep-link resolve cleanly | Vitest |
| E05-REQ-02c | Run `--ds-only --dry-run` and `pnpm site:sync && pnpm site:check` | Both exit `0`; `../ORCIA-DS` remains untouched | CLI check |

Verify: Unit tests confirm `WorkflowPortAnchor` tones/states and catalog route filtering, `--ds-only --dry-run` passes without mutating `../ORCIA-DS`, and `pnpm site:sync && pnpm site:check` pass.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-05-processes-execution-and-2d-workflow-studio/epic-05-processes-execution-and-2d-workflow-studio.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [WorkflowPortAnchor.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/proposals/primitives/WorkflowPortAnchor.tsx), [WorkflowStudioView.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/WorkflowStudioView.tsx)
