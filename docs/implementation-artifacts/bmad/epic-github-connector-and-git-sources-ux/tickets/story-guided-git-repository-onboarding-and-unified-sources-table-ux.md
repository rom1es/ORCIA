---
id: 2
type: story
title: "Guided Git Repository Onboarding and Unified Sources Table UX"
parent: "epic-github-connector-and-git-sources-ux"
covers: [REQ-06, REQ-07, REQ-08]
okrs: [OKR-2]
invariants: [INV-1, INV-2, INV-4, INV-5]
context:
  - packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachBaseFields.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx
  - apps/web/src/i18n/locales/epic18_sources_labels_fr.ts
after: [1]
refined: true
hitl: false
risk: medium
---

# Guided Git Repository Onboarding and Unified Sources Table UX

## Description

Replaces the generic 12-field attach modal with a URL-driven Git repository onboarding flow featuring one unified access selector (`Public`, `SSH Deploy Key`, `Platform Connector`), and eliminates contradictory status badges and raw enums in the Workspace Sources table.

## Requirements

- **REQ-06 (OKR-2) — Guided Git Repository Attach Modal:** WHEN a workspace lead attaches a Git repository, the modal shall auto-detect provider and alias from URL and hide manual `scheme` fields.
- **REQ-07 (OKR-2) — Single Unified Git Access Selector:** WHEN configuring a Git repository, the modal shall present one access selector (`Public`, `SSH Deploy Key`, `Platform Connector`) without duplicate identity blocks.
- **REQ-08 (OKR-2) — Unified Sources Table Health & Labels:** WHEN rendering Workspace Sources, each row shall show localized nature labels, provider-accurate delegation copy, and one non-contradictory health status badge.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Write-Only Secret & SSH Key Vault), `INV-2` (SSRF & Git Transport Guard), `INV-4` (Single Unified Source Health State), `INV-5` (Backward Compatibility & AD-17 Gates)
- Must not change: Existing non-Git (`DOCUMENT_KB`, `WORK_TRACKER`, `RELATIONAL_SCHEMA`) attach capabilities and RAG embedding guard behavior.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-06 | Paste `https://github.com/romles/ORCIA` or `git@github.com:org/app.git` | Modal infers alias, scheme, and provider automatically without manual `scheme` input | Vitest modal test |
| REQ-07 | Switch between `Public`, `SSH Deploy Key`, and `Platform Connector` | Single access block renders compatible Git connectors or inline SSH public key copy + live test | Vitest modal test |
| REQ-08 | Row with `sync_status=PAUSED_REFERENT_RENEWAL_REQUIRED` or `SYNC_ERROR` | Displays localized nature pill, accurate delegation banner, and single non-contradictory health status | Vitest & domain unit tests |

Verify: Pasting a GitHub URL in `+ Rattacher une Source` auto-fills the repo alias, offers one clean access choice with live test, and shows one consistent health badge in the table.

## References

- parent — `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/epic-github-connector-and-git-sources-ux.md`, section Requirements
- governance — `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py`, `evaluate_codegraph_governance_health`
- modal — `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx`, `WorkspaceSourceAttachModal`
- row — `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx`, `WorkspaceSourcesMasterRow`

## Notes

- None.
