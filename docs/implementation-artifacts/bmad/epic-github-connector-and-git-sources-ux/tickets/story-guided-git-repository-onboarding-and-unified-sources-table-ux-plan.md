---
title: 'Guided Git Repository Onboarding and Unified Sources Table UX'
type: feature
ticket: '2'
created: '2026-12-13'
status: built
baseline_revision: '5ab7cc97276fff9176cbb7ec298a2978efc45375' # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: 'quick'
review_source: 'subagent:795ae9aa-d8ea-4b59-b4b9-ddf4e09ca310'
lenses_ran: ['quick']
review_loop_iteration: 1
context:
  - packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachBaseFields.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx
  - apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx
  - apps/web/src/i18n/locales/epic18_sources_labels_fr.ts
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-06`, `REQ-07`, `REQ-08`, `OKR-2`, `INV-1`, `INV-2`, `INV-4`, `INV-5`

**Problem:** Attaching a Git repository currently dumps a 12-field form with a manual `scheme` input, unfiltered non-Git connectors, and duplicate RAG/GitNexus identity blocks, while the Workspace Sources table displays raw `SOURCE_CODE` enum strings, hardcoded `Jira / GitLab` delegation copy, and contradictory paused/error + synced/ready badges on the same row.

**Approach:** Replace the `SOURCE_CODE` modal flow with URL-first auto-detection (provider, alias, hidden `scheme`) plus one unified Git access selector (`Public`, `SSH Deploy Key`, `Platform Connector`) wired to Story 1's `/ssh-key` and `/probe` endpoints, and unify source health evaluation across `workspace_sources_governance.py` and the Sources table with localized nature pills and provider-accurate delegation copy.

## Boundaries & Constraints

**Always:**
- `INV-1`: Never expose plaintext PATs or SSH private keys in UI state, responses, or logs; display only `ssh_public_key` (`ssh-ed25519 ...`) and `SHA256:...` fingerprint via Story 1 endpoints.
- `INV-2`: Guard Git repository URIs against unsupported schemes (`file://`, `ext::`), flag injection (`-...`), and metadata/loopback targets client-side while preserving authoritative backend SSRF validation.
- `INV-4`: Never render a paused or error health badge simultaneously with a healthy `SYNCED` or `READY` badge on the same workspace source row (both in domain health evaluation and table rendering).
- `INV-5`: Preserve existing non-Git (`DOCUMENT_KB`, `WORK_TRACKER`, `RELATIONAL_SCHEMA`) attach flows, RAG embedding guard behavior, Story 1 API contracts, and 100% FR/EN typed i18n parity (`R-CORE-10`, zero UX Rule 3.1 jargon, all touched files `<= 400 L`).

**Never:**
- Do not modify Story 3 worker files (`apps/worker/src/orcia_worker/codegraph_indexer.py`, ref `3`) or add `WEBHOOK_PUSH` setup instructions (ref `3`).
- Do not modify Alembic migrations or OpenAPI schemas (reuse Story 1 `/ssh-key` and `/probe` contracts verbatim).
- Do not persist `'gitlab'` in `workspace_datasources.scheme` (PG18 `connector_schemes` FK allows `'github'` and `'git'`, not `'gitlab'`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-06 | GitHub HTTPS & SCP URL paste | `https://github.com/romles/ORCIA` or `git@github.com:org/app.git` | Infers provider `GITHUB`, `scheme="github"`, alias `ORCIA` / `app`, hides manual `scheme` input | Preserves user-edited alias if manually modified first |
| REQ-06 | GitLab / generic Git URL | `https://gitlab.corp.internal/core/services.git` | Infers provider `GITLAB` (pill `GitLab`), persists `scheme="git"` (FK-safe), alias `services` | Invalid/unsafe URI (`file://`, `ext::`, `-u...`) shows inline `INV-2` error |
| REQ-07 | Switch Git access modes | Toggle `Public`, `SSH Deploy Key`, `Platform Connector` | Single access block renders: Public (no creds), SSH (generate/copy `ssh-ed25519 ...` + live probe), Connector (only `GITHUB`/`GITLAB` connectors + live probe); zero duplicate RAG/GitNexus identity blocks | Non-lead disables SSH key gen; empty Git connectors shows guidance |
| REQ-07 / INV-5 | Non-Git source attach | Select `DOCUMENT_KB` / `WORK_TRACKER` / `RELATIONAL_SCHEMA` (with active embedding model) | Keeps manual `scheme`, full connector list, RAG identity block, and RAG embedding guard intact | No active embedding model keeps non-Git options disabled |
| REQ-08 / INV-4 | Paused or errored row health | `sync_status=PAUSED_REFERENT_RENEWAL_REQUIRED` or `freshness_status=SYNC_ERROR` or `codegraph_status=ERROR` (even with `freshness_status=SYNCED`/`codegraph_status=READY`) | Renders localized nature pill (no raw `SOURCE_CODE`), provider-accurate delegation copy, and one unified amber/crimson health badge with zero simultaneous `SYNCED`/`READY` badges | Keeps `rag-sync-paused-badge-*` & `renew-referent-btn-*` actionable when paused |

</frozen-after-approval>

## Code Map

Baseline symbols: `.agent_check/tmp/scout_pack-story-guided-git-repository-onboarding-and-unified-sources-table-ux.md`.

- `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py` -- Extend `evaluate_codegraph_governance_health` with optional `sync_status`/`sync_status_reason`/`freshness_status` (preserving `ERROR` and propagating paused/error states) and add pure `resolve_unified_source_health` (`INV-4`).
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py` -- Pass evaluated `sync_status`, `sync_status_reason`, and `freshness_status` into `evaluate_codegraph_governance_health` in `row_to_datasource_record`.
- `apps/web/src/features/workspaces/sources/gitSourceOnboardingHelpers.ts` -- New (`<= 160 L`) pure Git URL parser (provider/alias/FK-safe `scheme`/`targetRef` inference), client-side `INV-2` URI guard, compatible Git connector filter, and edit-mode access inference.
- `apps/web/src/features/workspaces/sources/sourceHealthHelpers.ts` -- New (`<= 130 L`) pure `resolveUnifiedSourceHealth`, localized nature pill mapper, and provider-accurate delegation banner formatter.
- `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachGitAccessSection.tsx` -- New (`<= 240 L`) single unified Git access selector (`Public`, `SSH Deploy Key`, `Platform Connector`) with inline Ed25519 copy (`INV-1`) and live Git probe panel.
- `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx`, `WorkspaceSourceAttachBaseFields.tsx`, `WorkspaceSourceAttachSyncFields.tsx`, `WorkspaceSourceAttachCodegraphFields.tsx` -- URL-first `SOURCE_CODE` onboarding, hidden `scheme` & duplicate identity blocks for Git, inline save+SSH-key & probe wiring, non-Git preserved (`INV-5`).
- `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx`, `WorkspaceSourcesMasterTable.tsx`, `apps/web/src/features/workspaces/WorkspaceSourcesRagTab.tsx` -- Localized nature pills, unified non-contradictory row health badges, provider-accurate delegation banner, datasource SSH-key & probe handlers.
- `apps/web/src/i18n/locales/epic18_sources_labels*.ts`, `category_a_controller_labels*.ts` -- Bilingual FR/EN typed labels (`R-CORE-10`, zero UX Rule 3.1 jargon).

## Tasks & Acceptance

**Execution (Lot 1 — Backend Unified Health & Domain Tests):**
- [x] `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py` & `sql_workspace_datasources_queries.py` -- Propagate `sync_status`/`freshness_status` into `evaluate_codegraph_governance_health`, preserve `ERROR`, and add `resolve_unified_source_health` -- `REQ-08`, `INV-4`.
- [x] `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py` & `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` -- Extend unit & PG18 integration matrices verifying zero paused/error + ready contradictions -- `REQ-08`, `INV-4`, `INV-5`.

**Execution (Lot 2 — Guided Git Onboarding Modal, Unified Sources Table, i18n & Tests):**
- [x] `apps/web/src/features/workspaces/sources/gitSourceOnboardingHelpers.ts`, `sourceHealthHelpers.ts`, `WorkspaceSourceAttachGitAccessSection.tsx` -- Pure URL auto-detection/SSRF syntax guard, unified health/nature/delegation helpers, and single Git access selector UI -- `REQ-06`, `REQ-07`, `REQ-08`, `INV-1`, `INV-2`, `INV-4`.
- [x] `WorkspaceSourceAttachModal.tsx`, `WorkspaceSourceAttachBaseFields.tsx`, `WorkspaceSourceAttachSyncFields.tsx`, `WorkspaceSourceAttachCodegraphFields.tsx`, `WorkspaceSourcesRagTab.tsx` -- Wire guided Git modal, hide `scheme` & duplicate identity blocks for `SOURCE_CODE`, wire inline SSH key gen/copy & live Git probe, preserve non-Git flows -- `REQ-06`, `REQ-07`, `INV-5`.
- [x] `WorkspaceSourcesMasterRow.tsx`, `WorkspaceSourcesMasterTable.tsx`, `epic18_sources_labels*.ts`, `category_a_controller_labels*.ts` -- Localized nature pills, single non-contradictory health badge, provider-accurate delegation copy, 100% FR/EN parity -- `REQ-08`, `INV-4`, `R-CORE-10`.
- [x] `apps/web/src/__tests__/vitestConnectorsMockHandlers.ts`, `apps/web/src/__tests__/story-guided-git-sources-onboarding-and-unified-health.test.tsx`, `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` -- Add datasource `/ssh-key` & `/probe` Vitest mocks, full `REQ-06..08` + `INV-4` Vitest matrix, and update Playwright E2E for hidden Git `scheme` + guided onboarding checks -- `OKR-2`, `REQ-06`, `REQ-07`, `REQ-08`.

**Acceptance Criteria:**
- REQ-06: WHEN a workspace lead pastes a GitHub/GitLab/Git HTTPS or `git@` URL into Attach Source, the modal shall infer provider, FK-safe `scheme`, and alias without showing a manual `scheme` input.
- REQ-07: WHEN configuring a `SOURCE_CODE` repository, the modal shall show one unified access selector (`Public`, `SSH Deploy Key`, `Platform Connector`) with filtered Git connectors, inline Ed25519 key copy, and live probe diagnostics without duplicate RAG/GitNexus identity blocks.
- REQ-08: WHEN Workspace Sources renders any row, it shall show a localized nature label, provider-accurate delegation copy, and one non-contradictory health status badge across all `sync_status`/`freshness_status`/`codegraph_status` combinations.

## Implementation Notes

- Backend unified source health (`evaluate_codegraph_governance_health` + `resolve_unified_source_health`) propagates `PAUSED_REFERENT_RENEWAL_REQUIRED` and `SYNC_ERROR` / `ERROR` consistently in `sql_workspace_datasources_queries.py`.
- Guided `SOURCE_CODE` onboarding in `WorkspaceSourceAttachModal` uses `gitSourceOnboardingHelpers.ts` (auto-detecting provider, alias, targetRef, FK-safe `scheme` `"github"`/`"git"`, and `INV-2` client URI guard) + `WorkspaceSourceAttachGitAccessSection.tsx` (`Public`, `SSH Deploy Key`, `Platform Connector` + inline Ed25519 keygen & live probe).
- `WorkspaceSourcesMasterTable`, `WorkspaceSourcesMasterRow`, and `WorkspaceSourcesRagTab` use `sourceHealthHelpers.ts` for localized nature labels, provider-accurate delegation copy, and single non-contradictory health badges (`INV-4`).
- All touched/created production files remain `<= 400 L`.

## Plan Change Log

## Review Triage Log

- `[quick]` (`795ae9aa-d8ea-4b59-b4b9-ddf4e09ca310`): Fixed `WorkspaceSourcesMasterRow.tsx` (`!ds.codegraph_enabled` now renders neutral `disabledBadge` even when row sync/freshness is paused/error) and `WorkspaceSourceAttachModal.tsx` (`ensureDatasourceId` syncs unsaved edits via `PATCH` before `/ssh-key` or `/probe`, with `WorkspaceSourcesRagTab.tsx` stripping `scheme` for strict OpenAPI `UpdateWorkspaceDatasourceRequest`).

## Design Notes

- Keep `scheme` persisted as `"github"` for GitHub hosts and `"git"` for GitLab/generic Git hosts (never `"gitlab"`, which is absent from PG18 `connector_schemes` FK).
- Track `aliasManuallyEdited` in `WorkspaceSourceAttachModal` so pasting a URL auto-fills `alias` for users while preserving explicit aliases filled first by existing tests (`story-18-1`, `story-25-5`, `shell-org-and-workspaces-studio`, `e2e/17`).
- Keep all touched/created files `<= 400 L` by splitting URL parsing, unified health resolution, and the Git access selector into sibling modules.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariants |
| :--- | :--- | :--- | :--- |
| `L1a` | `Extend` | `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py` | Verifies `evaluate_codegraph_governance_health` paused/error propagation and `resolve_unified_source_health` across all combinations (`REQ-08`, `INV-4`, `INV-5`). |
| `L1b` | `N/A` | N/A | No OpenAPI or `@orcia/api-client` schema changes; reuses Story 1 `/ssh-key` and `/probe` endpoints verbatim. |
| `L2` | `Extend` | `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` | Verifies PG18 `SharedIntegrationTopology` `row_to_datasource_record` never projects `PAUSED_REFERENT_RENEWAL_REQUIRED` with `codegraph_status=READY` (`INV-4`, `INV-5`). |
| `L3` | `Create` | `apps/web/src/__tests__/story-guided-git-sources-onboarding-and-unified-health.test.tsx`, `apps/web/src/__tests__/vitestConnectorsMockHandlers.ts`, `apps/web/src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts` | Covers `REQ-06` URL auto-detection & hidden `scheme`, `REQ-07` single access selector + SSH copy + live probe, `REQ-08` localized nature/delegation/unified health, and 100% FR/EN parity (`OKR-2`, `INV-1`, `INV-2`, `INV-4`, `INV-5`). |
| `L4` | `N/A` | N/A | No LLM prompt, agent tool loop, or cassette flow modified by Story 2. |
| `Security` | `N/A` | N/A | Backend anti-SSRF and AES-256-GCM vault invariants (`INV-1`, `INV-2`) remain enforced in Story 1's `tests/security/test_ssrf_policy_matrix.py`; client-side URI guard is tested in `L3`. |
| `L5` | `Extend` | `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` | Updates `SOURCE_CODE` E2E attach flow for hidden `scheme` and verifies guided Git onboarding, localized nature pill, and unified health badge (`REQ-06..08`). |

**Commands:**
- `.venv/bin/pytest tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py --no-cov -q` -- expected: all pass
- `pnpm --filter @orcia/web test -- --run src/__tests__/story-guided-git-sources-onboarding-and-unified-health.test.tsx src/__tests__/story-18-1-workspace-sources-route-modal-and-f5.test.tsx src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx src/__tests__/story-25-5-assistant-unlocked-and-rag-source-blocked.test.tsx src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts` -- expected: all pass
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` -- expected: exit 0
