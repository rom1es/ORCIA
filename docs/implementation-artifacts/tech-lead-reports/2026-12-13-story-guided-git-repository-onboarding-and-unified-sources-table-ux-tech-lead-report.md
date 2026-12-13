---
date: 2026-12-13
story: "story-guided-git-repository-onboarding-and-unified-sources-table-ux"
domain: "General (feature)"
summary: "Replace the raw 12-field source attach form with a guided Git onboarding flow (URL auto-detection, single access selector) and unify the Workspace Sources table labels, provider copy, and health badg…"
status: built
route: dispatch
baseline_commit: "5ab7cc97276fff9176cbb7ec298a2978efc45375" # pragma: allowlist secret
review_loop_iteration: 1
---

# story-guided-git-repository-onboarding-and-unified-sources-table-ux — Guided Git Repository Onboarding and Unified Sources Table UX

- **Date**: 2026-12-13
- **Story / Sprint Key**: `story-guided-git-repository-onboarding-and-unified-sources-table-ux`
- **Capability(ies)**: `REQ-06`, `REQ-07`, `REQ-08`
- **Author / Context**: Replace the raw 12-field source attach form with a guided Git onboarding flow (URL auto-detection, single access selector) and unify the Workspace Sources table labels, provider copy, and health badges. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** `REQ-06`, `REQ-07`, `REQ-08`, `OKR-2`, `INV-1`, `INV-2`, `INV-4`, `INV-5`

**Problem:** Attaching a Git repository currently dumps a 12-field form with a manual `scheme` input, unfiltered non-Git connectors, and duplicate RAG/GitNexus identity blocks, while the Workspace Sources table displays raw `SOURCE_CODE` enum strings, hardcoded `Jira / GitLab` delegation copy, and contradictory paused/error + synced/ready badges on the same row.

**Approach:** Replace the `SOURCE_CODE` modal flow with URL-first auto-detection (provider, alias, hidden `scheme`) plus one unified Git access selector (`Public`, `SSH Deploy Key`, `Platform Connector`) wired to Story 1's `/ssh-key` and `/probe` endpoints, and unify source health evaluation across `workspace_sources_governance.py` and the Sources table with localized nature pills and provider-accurate delegation copy.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-13T07:03:07Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/tickets/story-guided-git-repository-onboarding-and-unified-sources-table-ux.md`
- **Story ID**: `story-guided-git-repository-onboarding-and-unified-sources-table-ux`
- **Targets**: `8` | **Query tokens**: `and, git, guided, onboarding, repository, req, sources, table, unified`
- **Scope Ceiling**: `8/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachBaseFields.tsx` (`137` L, compact): 3 symbol(s)
- `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx` (`115` L, compact): 5 symbol(s)
- `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx` (`284` L, bounded-read required (>200 L)): 2 symbol(s)
- `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx` (`131` L, compact): 2 symbol(s)
- `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx` (`198` L, compact): 2 symbol(s)
- `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx` (`223` L, bounded-read required (>200 L)): 3 symbol(s)
- `apps/web/src/i18n/locales/epic18_sources_labels_fr.ts` (`110` L, compact): 1 symbol(s)
- `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py` (`257` L, bounded-read required (>200 L)): 5 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachBaseFields.tsx:5-9` | `export WorkspaceSourceNature` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachBaseFields.tsx:11-39` | `export WorkspaceSourceAttachBaseFieldsProps` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachBaseFields.tsx:41-137` | `export WorkspaceSourceAttachBaseFields` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx:4-13` | `export modalInputStyle` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx:15-17` | `export FormInputProps` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx:19-32` | `export FormInput` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx:34-49` | `export WorkspaceSourceAttachCodegraphFieldsProps` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx:51-115` | `export WorkspaceSourceAttachCodegraphFields` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx:18-30` | `export WorkspaceSourceAttachModalProps` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx:49-284` | `export WorkspaceSourceAttachModal` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx:5-28` | `export WorkspaceSourceAttachSyncFieldsProps` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx:30-131` | `export WorkspaceSourceAttachSyncFields` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx:7-26` | `export WorkspaceSourcesMasterRowProps` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx:28-198` | `export WorkspaceSourcesMasterRow` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx:10-15` | `export SourcesNatureFilter` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx:17-32` | `export WorkspaceSourcesMasterTableProps` |
| `apps/web/src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx:36-223` | `export WorkspaceSourcesMasterTable` |
| `apps/web/src/i18n/locales/epic18_sources_labels_fr.ts:3-110` | `export EPIC18_SOURCES_LABELS_FR` |
| `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py:70-81` | `def infer_source_nature_from_scheme` |
| `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py:84-87` | `def can_manage_workspace_codegraph` |
| `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py:91-123` | `class WorkspaceDatasourceRecord` |
| `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py:126-198` | `def evaluate_codegraph_governance_health` |
| `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py:201-257` | `def evaluate_datasource_sync_health` |

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L87, `test_can_manage_workspace_codegraph_matrix`:L204, `test_codegraph_read_span_anti_path_traversal`:L237, `test_codegraph_read_span_bounds_validation`:L254 (+1)] *(via reverse_import:orcia_api.routers.datasource_webhooks, reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness)*
- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` [canonical; parametrize: `test_requester_delegation_intersection_matrix`:L157, `test_workspace_acl_and_broker_denial_matrix`:L187, `test_human_approval_v5_and_anchor_gates_matrix`:L221] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._runtime_delegation)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via reverse_import:orcia_core.permissions, reverse_import:tests.unit.fakes)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via reverse_import:orcia_core.permissions, reverse_import:tests.security._routes_hardening_cases)*
- `tests/security/test_story_20_1_delegation_and_audit_isolation.py` [legacy-story-file] *(via reverse_import:orcia_core.permissions, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.pack_import_deps, reverse_import:orcia_core.packs)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- *(+21 more)*
##### Unit (`tests/unit/`)
- `tests/unit/connectors/test_git_deploy_key_and_probe.py` [canonical] *(via reverse_import:orcia_api.routers._git_connector_probe_routes, reverse_import:orcia_api.routers.enterprise_connectors)*
- `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py` [legacy-story-file; parametrize: `test_infer_source_nature_from_scheme`:L47] *(via reverse_import:orcia_core.permissions, reverse_import:orcia_core.permissions.crypto)*
- `tests/unit/test_story_26_7_unified_turn_engine_and_mcp.py` [legacy-story-file] *(via reverse_import:orcia_api.routers._assistant_turn_finalizer, reverse_import:orcia_core.orchestration._assistant_turn_engine_citations)*
- `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py` [legacy-story-file] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.roles)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py` [legacy-story-file] *(via reverse_import:orcia_connectors.bounded_workflow_v2, reverse_import:orcia_core.permissions)*
- `tests/unit/core/test_reflexive_llm_stream_and_gate_adapters.py` [canonical] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents.errors)*
- `tests/unit/packs/test_soft_pack_activation_and_preflight.py` [canonical] *(via reverse_import:orcia_api.routers._pack_readiness_preflight, reverse_import:orcia_api.routers._workspace_packs_guards)*
- *(+200 more)*
##### Contract & Evals
- `tests/evals/test_assistant_and_ontology_evals.py` [canonical; parametrize: `test_golden_assistant_and_ontology_case`:L73] *(via reverse_import:orcia_core.ontology, reverse_import:orcia_core.ontology.errors)*
- `tests/evals/test_assistant_tool_output_injection.py` [canonical; parametrize: `test_golden_tool_output_injection_neutralized`:L94] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.orchestration.assistant_harness)*
- `tests/evals/test_citations_golden_dataset.py` [canonical; parametrize: `test_golden_case_keeps_valid_and_strips_phantom_citations`:L72] *(via reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard, reverse_import:orcia_core.orchestration.assistant_turn_engine)*
- `tests/evals/test_live_model_evals_drift.py` [canonical] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_sanitization)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop, reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard)*
- `tests/evals/test_story_26_5_ontology_relevance_evals.py` [legacy-story-file; parametrize: `test_golden_ontology_relevance_axioms_and_hat_translation_in_layer_2`:L113] *(via reverse_import:orcia_core.ontology, reverse_import:orcia_core.ontology.context_ranker)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts, reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via reverse_import:tests.integration.api._assistant_turn_engine_pg18_helpers, reverse_import:tests.integration.api._pg18_story_26_5_helpers)*
- `tests/integration/api/test_dbos_return_loops_and_claim_check.py` [canonical; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, reverse_import:tests.integration.api._story_30_3_fixtures)*
- `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_core.bootstrap._internal.sql_org_units_queries, reverse_import:tests.integration._shared_topology_fixture)*
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, reverse_import:orcia_core.bootstrap._internal.smtp_otp_delivery)*
- `tests/integration/api/test_story_16_1_sources_surgical_api.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/bootstrap.py)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:tests.integration.api._story_17_3_fixtures, router_prefix:apps/api/src/orcia_api/routers/_auth_session_routes.py)*
- `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:tests.integration._shared_topology_fixture, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- *(+103 more)*
##### Frontend (`Vitest` / `Playwright`)
- Vitest related `apps/web`: `src/features/workspaces/sources/WorkspaceSourceAttachBaseFields.tsx`, `src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx`, `src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx`, `src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx`, `src/features/workspaces/sources/WorkspaceSourcesMasterRow.tsx`, `src/features/workspaces/sources/WorkspaceSourcesMasterTable.tsx`
- `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` *(query-match)*
- `apps/web/src/__tests__/story-18-1-workspace-sources-route-modal-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-25-2-shell-9-items-org-admin-and-unified-scope.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-28-3-scoped-sources-deliverables-and-members-tabs.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-002` | Catalogue fédéré multi-sources (db/git/nexus/confluence/jira) et surc… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-004` | Workflows système d'amorçage Jour 0 et onboarding d'équipe | feature | live | runtime | UJ-13 | 1 |
| `CAP-030` | Sandbox hors processus bimodale (wasmtime T1 / conteneur T2) et gates… | feature | live | runtime | UJ-6 | 1 |
| `CAP-054` | Hub Connecteurs (Git, Jira, Confluence, SMTP_MAIL) et gestion des sec… | feature | live | runtime | UJ-15 | 1 |
| `CAP-065` | Registre de provenance auditable immuable (`audit_ledger` append-only… | feature | live | runtime | UJ-8, UJ-14 | 1 |
| `CAP-083` | Atelier orcia-pack-builder (processus 1-5, generate-and-attach, valid… | feature | live | runtime | UJ-10, UJ-19 | 1 |
| `CAP-180` | Refonte Multi-Nature des Sources d'Espace (/workspaces/$wsId/sources)… | feature | live | runtime | UJ-18 | 1 |
| `CAP-200` | Provenance auditable immuable (audit_ledger append-only), comptabilit… | feature | live | runtime | UJ-8 | 3 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |
| `apps/web/src/__tests__/setup/dnaMechanismsMockHandlers.ts` | Vitest setup/mock helper module. | `handleDnaMechanismsMockRoute` |

**Always:**
- `INV-1`: Never expose plaintext PATs or SSH private keys in UI state, responses, or logs; display only `ssh_public_key` (`ssh-ed25519 ...`) and `SHA256:...` fingerprint via Story 1 endpoints.
- `INV-2`: Guard Git repository URIs against unsupported schemes (`file://`, `ext::`), flag injection (`-...`), and metadata/loopback targets client-side while preserving authoritative backend SSRF validation.
- `INV-4`: Never render a paused or error health badge simultaneously with a healthy `SYNCED` or `READY` badge on the same workspace source row (both in domain health evaluation and table rendering).
- `INV-5`: Preserve existing non-Git (`DOCUMENT_KB`, `WORK_TRACKER`, `RELATIONAL_SCHEMA`) attach flows, RAG embedding guard behavior, Story 1 API contracts, and 100% FR/EN typed i18n parity (`R-CORE-10`, zero UX Rule 3.1 jargon, all touched files `<= 400 L`).

**Never:**
- Do not modify Story 3 worker files (`apps/worker/src/orcia_worker/codegraph_indexer.py`, ref `3`) or add `WEBHOOK_PUSH` setup instructions (ref `3`).
- Do not modify Alembic migrations or OpenAPI schemas (reuse Story 1 `/ssh-key` and `/probe` contracts verbatim).
- Do not persist `'gitlab'` in `workspace_datasources.scheme` (PG18 `connector_schemes` FK allows `'github'` and `'git'`, not `'gitlab'`).

### 1.3 Acceptance Criteria
- REQ-06: WHEN a workspace lead pastes a GitHub/GitLab/Git HTTPS or `git@` URL into Attach Source, the modal shall infer provider, FK-safe `scheme`, and alias without showing a manual `scheme` input.
- REQ-07: WHEN configuring a `SOURCE_CODE` repository, the modal shall show one unified access selector (`Public`, `SSH Deploy Key`, `Platform Connector`) with filtered Git connectors, inline Ed25519 key copy, and live probe diagnostics without duplicate RAG/GitNexus identity blocks.
- REQ-08: WHEN Workspace Sources renders any row, it shall show a localized nature label, provider-accurate delegation copy, and one non-contradictory health status badge across all `sync_status`/`freshness_status`/`codegraph_status` combinations.

- **Ticket `verify`**: Vitest tests confirm Git URL provider/alias auto-detection, single Public/SSH/Connector access selection, localized nature labels, and zero contradictory paused+ready row states.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-06 | GitHub HTTPS & SCP URL paste | `https://github.com/romles/ORCIA` or `git@github.com:org/app.git` | Infers provider `GITHUB`, `scheme="github"`, alias `ORCIA` / `app`, hides manual `scheme` input | Preserves user-edited alias if manually modified first |
| REQ-06 | GitLab / generic Git URL | `https://gitlab.corp.internal/core/services.git` | Infers provider `GITLAB` (pill `GitLab`), persists `scheme="git"` (FK-safe), alias `services` | Invalid/unsafe URI (`file://`, `ext::`, `-u...`) shows inline `INV-2` error |
| REQ-07 | Switch Git access modes | Toggle `Public`, `SSH Deploy Key`, `Platform Connector` | Single access block renders: Public (no creds), SSH (generate/copy `ssh-ed25519 ...` + live probe), Connector (only `GITHUB`/`GITLAB` connectors + live probe); zero duplicate RAG/GitNexus identity blocks | Non-lead disables SSH key gen; empty Git connectors shows guidance |
| REQ-07 / INV-5 | Non-Git source attach | Select `DOCUMENT_KB` / `WORK_TRACKER` / `RELATIONAL_SCHEMA` (with active embedding model) | Keeps manual `scheme`, full connector list, RAG identity block, and RAG embedding guard intact | No active embedding model keeps non-Git options disabled |
| REQ-08 / INV-4 | Paused or errored row health | `sync_status=PAUSED_REFERENT_RENEWAL_REQUIRED` or `freshness_status=SYNC_ERROR` or `codegraph_status=ERROR` (even with `freshness_status=SYNCED`/`codegraph_status=READY`) | Renders localized nature pill (no raw `SOURCE_CODE`), provider-accurate delegation copy, and one unified amber/crimson health badge with zero simultaneous `SYNCED`/`READY` badges | Keeps `rag-sync-paused-badge-*` & `renew-referent-btn-*` actionable when paused |

- Keep `scheme` persisted as `"github"` for GitHub hosts and `"git"` for GitLab/generic Git hosts (never `"gitlab"`, which is absent from PG18 `connector_schemes` FK).
- Track `aliasManuallyEdited` in `WorkspaceSourceAttachModal` so pasting a URL auto-fills `alias` for users while preserving explicit aliases filled first by existing tests (`story-18-1`, `story-25-5`, `shell-org-and-workspaces-studio`, `e2e/17`).
- Keep all touched/created files `<= 400 L` by splitting URL parsing, unified health resolution, and the Git access selector into sibling modules.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `packages/orcia-core/src/orcia_core/permissions/workspace_sources_governance.py` & `sql_workspace_datasources_queries.py` -- Propagate `sync_status`/`freshness_status` into `evaluate_codegraph_governance_health`, preserve `ERROR`, and add `resolve_unified_source_health` -- `REQ-08`, `INV-4`.
- [x] `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py` & `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` -- Extend unit & PG18 integration matrices verifying zero paused/error + ready contradictions -- `REQ-08`, `INV-4`, `INV-5`.
- [x] `WorkspaceSourceAttachModal.tsx`, `WorkspaceSourceAttachBaseFields.tsx`, `WorkspaceSourceAttachSyncFields.tsx`, `WorkspaceSourceAttachCodegraphFields.tsx`, `WorkspaceSourcesRagTab.tsx` -- Wire guided Git modal, hide `scheme` & duplicate identity blocks for `SOURCE_CODE`, wire inline SSH key gen/copy & live Git probe, preserve non-Git flows -- `REQ-06`, `REQ-07`, `INV-5`.
- [x] `WorkspaceSourcesMasterRow.tsx`, `WorkspaceSourcesMasterTable.tsx`, `epic18_sources_labels*.ts`, `category_a_controller_labels*.ts` -- Localized nature pills, single non-contradictory health badge, provider-accurate delegation copy, 100% FR/EN parity -- `REQ-08`, `INV-4`, `R-CORE-10`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- [x] `apps/web/src/features/workspaces/sources/gitSourceOnboardingHelpers.ts`, `sourceHealthHelpers.ts`, `WorkspaceSourceAttachGitAccessSection.tsx` -- Pure URL auto-detection/SSRF syntax guard, unified health/nature/delegation helpers, and single Git access selector UI -- `REQ-06`, `REQ-07`, `REQ-08`, `INV-1`, `INV-2`, `INV-4`.
- [x] `apps/web/src/__tests__/vitestConnectorsMockHandlers.ts`, `apps/web/src/__tests__/story-guided-git-sources-onboarding-and-unified-health.test.tsx`, `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` -- Add datasource `/ssh-key` & `/probe` Vitest mocks, full `REQ-06..08` + `INV-4` Vitest matrix, and update Playwright E2E for hidden Git `scheme` + guided onboarding checks -- `OKR-2`, `REQ-06`, `REQ-07`, `REQ-08`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification / Invariants |
| :--- | :--- | :--- | :--- |
| `L1a` | `Extend` | `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py` | Verifies `evaluate_codegraph_governance_health` paused/error propagation and `resolve_unified_source_health` across all combinations (`REQ-08`, `INV-4`, `INV-5`). |
| `L1b` | `N/A` | N/A | No OpenAPI or `@orcia/api-client` schema changes; reuses Story 1 `/ssh-key` and `/probe` endpoints verbatim. |
| `L2` | `Extend` | `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` | Verifies PG18 `SharedIntegrationTopology` `row_to_datasource_record` never projects `PAUSED_REFERENT_RENEWAL_REQUIRED` with `codegraph_status=READY` (`INV-4`, `INV-5`). |
| `L3` | `Create` | `apps/web/src/__tests__/story-guided-git-sources-onboarding-and-unified-health.test.tsx`, `apps/web/src/__tests__/vitestConnectorsMockHandlers.ts`, `apps/web/src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts` | Covers `REQ-06` URL auto-detection & hidden `scheme`, `REQ-07` single access selector + SSH copy + live probe, `REQ-08` localized nature/delegation/unified health, and 100% FR/EN parity (`OKR-2`, `INV-1`, `INV-2`, `INV-4`, `INV-5`). |
| `L4` | `N/A` | N/A | No LLM prompt, agent tool loop, or cassette flow modified by Story 2. |
| `Security` | `N/A` | N/A | Backend anti-SSRF and AES-256-GCM vault invariants (`INV-1`, `INV-2`) remain enforced in Story 1's `tests/security/test_ssrf_policy_matrix.py`; client-side URI guard is tested in `L3`. |
| `L5` | `Extend` | `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` | Updates `SOURCE_CODE` E2E attach flow for hidden `scheme` and verifies guided Git onboarding, localized nature pill, and unified health badge (`REQ-06..08`). |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.56 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/mypy --strict apps/api apps/worker package…` |
| `lint-tests` | `PASS` | 0 | 7.84 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.23 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python -m pytest tests/unit/test_i18n_back…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.78 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python -m pytest tests/unit/test_integrati…` |
| `lint-imports` | `PASS` | 0 | 0.36 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/lint_spine.py --workspace d…` |
| `rules-lint` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.37 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/generate_test_fixture_index…` |
| `openapi-check` | `PASS` | 0 | 9.81 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/generate_vitest_openapi_moc…` |
| `coverage-gate` | `PASS` | 0 | 0.41 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python scripts/agent_check_lib/coverage_ga…` |
| `diff-cover` | `PASS` | 0 | 0.31 | `/home/romain/Documents/Projects/ORCIA-github-git-sources/.venv/bin/python -m diff_cover.diff_cover_tool /home…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `19,520,863` / `4,843,727` |
| Weighted Cost / Pro Share | `3,786,143.30` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `94.2%` / `8.5%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `6ec5fce0-7a0b-47aa-96e3-5b554288b160, 795ae9aa-d8ea-4b59-b4b9-ddf4e09ca310` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 83 | 17,436,025 | 96.9% | 80,051 | 2,557,073.10 | 67.5% |
| `gemini-4-hydrogen-tiered-high` | 10 | 689,974 | 84.6% | 15,883 | 228,351.50 | 6.0% |
| `gemini-4-neon-high` | 15 | 1,394,864 | 66.2% | 26,006 | 1,000,718.70 | 26.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 12 | 2,884,331 |
| `other_tool` | 7 | 1,387,956 |
| `poll_task` | 1 | 263,708 |
| `read_docs` | 1 | 22,827 |
| `read_src` | 27 | 3,664,692 |
| `read_test` | 11 | 1,703,641 |
| `run_test_or_check` | 9 | 2,076,325 |
| `shell_explore` | 21 | 3,930,233 |
| `write_docs` | 4 | 1,028,881 |
| `write_src` | 9 | 1,494,508 |
| `write_test` | 6 | 1,063,761 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- `[quick]` (`795ae9aa-d8ea-4b59-b4b9-ddf4e09ca310`): Fixed `WorkspaceSourcesMasterRow.tsx` (`!ds.codegraph_enabled` now renders neutral `disabledBadge` even when row sync/freshness is paused/error) and `WorkspaceSourceAttachModal.tsx` (`ensureDatasourceId` syncs unsaved edits via `PATCH` before `/ssh-key` or `/probe`, with `WorkspaceSourcesRagTab.tsx` stripping `scheme` for strict OpenAPI `UpdateWorkspaceDatasourceRequest`).
