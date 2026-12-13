---
date: 2026-12-13
story: "story-workspace-datasource-uri-authorization-and-rag-parity"
domain: "Security & RAG (feature)"
summary: "Authorize canonicalized attached `workspace_datasources` URI prefixes in `filter_allowed_source_uris_with_evaluator` while preserving ACL, confidential, and observer precedence, and add lexical fallb…"
status: built
route: dispatch
baseline_commit: "f98027de7e566e7a9057f64b44e7bf726487efab" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-workspace-datasource-uri-authorization-and-rag-parity — Workspace Datasource URI Authorization and RAG Parity

- **Date**: 2026-12-13
- **Story / Sprint Key**: `story-workspace-datasource-uri-authorization-and-rag-parity`
- **Capability(ies)**: `REQ-10`, `REQ-11`, `REQ-12`
- **Author / Context**: Authorize canonicalized attached `workspace_datasources` URI prefixes in `filter_allowed_source_uris_with_evaluator` while preserving ACL, confidential, and observer precedence, and add lexical fallback parity to `_rag_search`. | Risk: Tier-1 (`high`)
- **Associated Commits**: `8b21b986`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-10, REQ-11, REQ-12` | `INV-1, INV-3, INV-4, INV-6` | `OKR-3`

**Problem:** `filter_allowed_source_uris_with_evaluator` drops `https://` repository URIs attached via `workspace_datasources` so `Standard` mode (`SPEED_1_FAST`) omits repository `[S*]` citations, lacks centralized `READ_ONLY_OBSERVER`/`confidential://` precedence inside the evaluator guard, and `_rag_search` (`kb.search`) returns `[]` without an active embedding model instead of executing lexical BM25 fallback.

**Approach:** Add canonical URI prefix matching for active non-paused workspace datasources inside `prepare_server_source_uri_authorizer` and `filter_allowed_source_uris_with_evaluator` with strict deny-wins precedence over datasource prefixes, eliminate per-read DDL overhead in `list_workspace_datasources_from_postgres18` to preserve `< 50 ms` `SPEED_1_FAST` assembly, and bring `build_websearch_or_query` lexical BM25 parity to `_rag_search`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-13T17:49:05Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-workspace-datasource-uri-authorization-and-rag-parity.md`
- **Story ID**: `story-workspace-datasource-uri-authorization-and-rag-parity`
- **Targets**: `4` | **Query tokens**: `and, authorization, datasource, parity, rag, req, uri, workspace`
- **Scope Ceiling**: `4/15` files
- **Risk Tier Hint**: `Tier-1 (branches>=80%, mutmut>=75%)`
- **Tier-1 Files**: `apps/api/src/orcia_api/routers/_assistant_context_assembly.py`

#### 1. Target Symbols & Line Ranges
- `apps/api/src/orcia_api/dependencies/_assistant_guards.py` (`252` L, bounded-read required (>200 L)): 9 symbol(s)
- `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py` (`227` L, bounded-read required (>200 L)): 3 symbol(s)
- `apps/api/src/orcia_api/routers/_assistant_context_assembly.py` (`300` L, bounded-read required (>200 L)): 3 symbol(s)
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py` (`381` L, bounded-read required (>200 L)): 7 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py:21-23` | `def _is_observer_request` |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py:26-29` | `def require_not_observer_write` |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py:32-50` | `def _user_leads_org_or_ancestors` |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py:53-112` | `async def enforce_assistant_workspace_guard` |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py:115-132` | `async def can_user_manage_workspace_governance` |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py:135-150` | `async def resolve_assistant_workspace_uuid` |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py:153-202` | `def filter_allowed_source_uris_with_evaluator` |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py:205-225` | `async def prepare_server_source_uri_authorizer` |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py:228-241` | `async def resolve_server_allowed_source_uris` |
| `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py:40-104` | `async def collect_authorized_mcp_specs` |
| `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py:107-114` | `def _build_sql_rag_repo` |
| `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py:117-220` | `def build_tool_execution_callbacks` |
| `apps/api/src/orcia_api/routers/_assistant_context_assembly.py:47-64` | `class AssembledTurnContext` |
| `apps/api/src/orcia_api/routers/_assistant_context_assembly.py:67-246` | `async def assemble_real_workspace_context_for_turn_async` |
| `apps/api/src/orcia_api/routers/_assistant_context_assembly.py:249-300` | `def resolve_5_layers_and_ontology_from_request` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py:35-118` | `async def ensure_workspace_datasources_schema` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py:121-176` | `async def resolve_workspace_context` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py:179-256` | `def row_to_datasource_record` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py:274-287` | `async def build_datasource_record_from_conn` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py:290-324` | `async def list_workspace_datasources_from_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py:327-352` | `async def get_workspace_datasource_from_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py:355-381` | `async def count_workspace_datasources_by_workspace_ids_from_postgres18` |

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` [canonical; parametrize: `test_requester_delegation_intersection_matrix`:L157, `test_workspace_acl_and_broker_denial_matrix`:L187, `test_human_approval_v5_and_anchor_gates_matrix`:L221] *(via query-match)*
- `tests/security/test_story_25_1_personal_workspace_isolation.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.assistant_turns, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L92, `test_can_manage_workspace_codegraph_matrix`:L209, `test_codegraph_read_span_anti_path_traversal`:L242, `test_codegraph_read_span_bounds_validation`:L259 (+3)] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/workflows.py, router_prefix:apps/api/src/orcia_api/routers/workspace_packs.py)*
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/mcp_and_test_bench.py)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/security/test_story_7_4_observer_and_rbac_guards.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py, router_prefix:apps/api/src/orcia_api/routers/portal_and_help.py)*
- `tests/security/test_ssrf_policy_matrix.py` [canonical; parametrize: `test_llm_ssrf_guard_blocks_dangerous_endpoints`:L89, `test_llm_ssrf_guard_allows_legitimate_endpoints`:L124, `test_remote_bench_ssrf_policy_matrix`:L154, `test_connector_base_url_ssrf_blocks_unsafe_targets`:L182 (+5)] *(via reverse_import:orcia_api.routers.assistant_llm_bridge)*
- `tests/security/test_story_26_1_assistant_security_hardening.py` [legacy-story-file; parametrize: `test_cross_workspace_idor_rejected_for_uuid_and_slug`:L146] *(via reverse_import:orcia_api.routers.agents_and_skills, reverse_import:orcia_api.routers.assistant_llm_prompts)*
- `tests/security/test_story_26_1_review_hardening.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies._assistant_guards, reverse_import:orcia_api.routers.assistant_llm_prompts)*
- `tests/security/test_api_security_baseline.py` [canonical; parametrize: `test_observer_persona_claire_is_rejected_on_mutation_endpoints`:L85, `test_ssrf_blocked_on_auth_settings_test_oidc_and_smtp_connector`:L208, `test_non_platform_admin_and_observer_cannot_read_or_mutate_auth_settings`:L248] *(via router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py, router_prefix:apps/api/src/orcia_api/routers/agents_and_skills.py)*
- `tests/security/test_story_20_2_ontology_rbac_isolation.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/ontology_promotions.py)*
- `tests/security/test_story_22_1_security_guards.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/security/test_story_22_2_security_guards.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/security/test_story_22_3_security_guards.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/security/test_story_23_2_sse_e2e_fail_closed.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/security/test_story_26_10_assistant_security_redteam.py` [legacy-story-file; parametrize: `test_redteam_empty_evidence_turn_engine_scrubs_fabricated_uris_and_empty_sha256`:L325, `test_redteam_draft_agent_cannot_be_invoked_or_exposed_bilingual`:L351] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/agents_and_skills.py)*
- *(+2 more)*
##### Unit (`tests/unit/`)
- `tests/unit/test_workspace_context_and_rag_cache_guards.py` [canonical] *(via reverse_import:orcia_api.routers._assistant_ontology_context, reverse_import:orcia_api.routers._assistant_workspace_context)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, router_prefix:apps/api/src/orcia_api/routers/_assistant_thread_messages_routes.py)*
- `tests/unit/test_assistant_llm_resolver_and_rag_guards.py` [canonical] *(via reverse_import:orcia_api.routers.assistant_llm_resolver, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/unit/test_assistant_workspace_guards_and_sanitization.py` [canonical] *(via reverse_import:orcia_api.dependencies._assistant_guards, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/unit/test_story_26_6b_security_and_composition_root.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies._assistant_tools_helpers, reverse_import:orcia_api.dependencies.assistant_tools)*
- `tests/unit/packs/test_story_31_1_apm_codec_and_security.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py, router_prefix:apps/api/src/orcia_api/routers/workspace_packs.py)*
- `tests/unit/test_hybrid_rag_and_tripartite.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/portal_and_help.py)*
- `tests/unit/test_rag_reindexing_and_blocking.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/unit/test_rag_zero_embedding_and_assistant_decoupling.py` [canonical; parametrize: `test_api_assistant_and_federated_search_succeed_when_no_active_embedding_model`:L229] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_thread_messages_routes.py, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/unit/test_story_18_1_workspace_sources_multi_nature_and_codegraph.py` [legacy-story-file; parametrize: `test_infer_source_nature_from_scheme`:L48, `test_evaluate_codegraph_governance_health_paused_and_error_propagation`:L306, `test_resolve_unified_source_health_matrix`:L372] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/unit/test_story_25_1_personal_workspace_and_accostage.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/unit/test_story_29_2_workspace_patch_and_isolation.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py, router_prefix:apps/api/src/orcia_api/routers/portal_and_help.py)*
- `tests/unit/test_story_29_2_workspace_patch_and_sync.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/portal_and_help.py)*
- `tests/unit/packs/test_soft_pack_activation_and_preflight.py` [canonical] *(via reverse_import:orcia_api.routers._workspace_packs_guards, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/unit/packs/test_story_31_3_ontology_and_autocomplete.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.agents_and_skills, router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py)*
- `tests/unit/packs/test_story_31_5_delete_rbac_and_legacy_export.py` [legacy-story-file] *(via reverse_import:orcia_api.routers._entity_delete_rbac)*
- `tests/unit/test_accostage_and_backfill_optimizations.py` [canonical] *(via reverse_import:orcia_api.dependencies._assistant_guards)*
- `tests/unit/test_assistant_locale_and_tool_loop_i18n.py` [canonical; parametrize: `test_outbox_locale_messages_all_events_fr_and_en`:L232] *(via reverse_import:orcia_api.routers._assistant_turn_producer, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/unit/test_declarative_packs_and_durable_wizards_persistence.py` [canonical] *(via reverse_import:orcia_api.routers.packs)*
- *(+84 more)*
##### Contract & Evals
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.bootstrap._internal.sql_workspace_datasources_mutations)*
- `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/api/test_story_25_5_assistant_chat_only_and_rag_guard_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/integration/api/test_story_29_2_workspace_patch_and_isolation_pg18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/_workflows_delete_routes.py)*
- `tests/integration/api/test_workspace_datasource_sync_dramatiq_postgres18.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/api/test_story_26_1_assistant_security_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_api.routers.assistant_llm_resolver, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._assistant_turn_producer, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/integration/api/test_dbos_return_loops_and_claim_check.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
- `tests/integration/api/test_org_units_workspace_privacy_isolation_postgres18.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/executions_trace.py)*
- `tests/integration/api/test_story_18_1_workspace_sources_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/portal_and_help.py)*
- `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/api/test_story_25_1_personal_workspace_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/api/test_story_26_4b_pg18_threads_and_sharing.py` [legacy-story-file; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_thread_messages_routes.py, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` [legacy-story-file; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_thread_messages_routes.py, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/api/test_story_30_3_pending_runs_and_live_guard_postgres18.py` [legacy-story-file; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_workflows_delete_routes.py, router_prefix:apps/api/src/orcia_api/routers/workflows.py)*
- `tests/integration/api/test_story_30_5_agent_governance_and_lifecycle_pg18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/agents_and_skills.py)*
- *(+53 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/17-workspace-sources-codegraph-dna-and-ontology.spec.ts` *(query-match)*
- `apps/web/src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts` *(query-match)*
- `apps/web/src/__tests__/shell-org-and-workspaces-studio.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-18-1-workspace-sources-route-modal-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-22-1-workspace-uuid-and-identity.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-25-1-personal-workspace-accostage-and-processes.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-25-5-assistant-unlocked-and-rag-source-blocked.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-28-1-single-workspace-header-and-zero-uuid.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-29-2-workspace-patch-rollback-and-banner.test.tsx` *(query-match)*
- `apps/web/src/__tests__/workspaces-en-contributor-and-alert-audit.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/assistant-workspace-citations-and-tools.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/assistant-workspace-history-and-stream.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/workspace-governance-and-packs.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-084` | My Workspaces — glossary/ontology integration (option A) and pack-bui… | feature | live | runtime | UJ-18 | 1 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 1 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-011` | Incremental differentiated indexing and tripartite Confluence↔Jira↔Gi… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-020` | Workflow-as-code YAML/JSON and multi-audience artifact templates | feature | live | runtime | UJ-1, UJ-10 | 1 |
| `CAP-023` | Mandatory human anchors and arbitration / tie-break | feature | live | runtime | UJ-5 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/orgUnitsScopeHelpers.ts` | Vitest setup/mock helper module. | `computeOrgSubtreeAndAncestors`, `countAttachedWorkspacesForUnit`, `getAllMockKnownOrgUsers`, `hydrateMockOrgUnitsFromSetup`, `isMockUserKnown`, `resolveMockOrgActor`, `syncSetupOrgUnitsFromMock` |
| `apps/web/src/__tests__/setup/vitestEpic31WorkspacePacksMock.ts` | Vitest setup/mock helper module. | `handleVitestEpic31WorkspacePackRoute` |
| `apps/web/src/__tests__/setup/workspacesAndCatalogMockHandlers.ts` | Vitest setup/mock helper module. | `handleWorkspacesAndCatalogRoute` |
| `tests/integration/_shared_pg18_seeds_fixture.py` | Typed PG18 seed and Day-0 reset module helpers for Layer 2 integration tests. | `ActivatedPackSlotsResult`, `SeededWorkspaceAdmin`, `activate_pack_with_slots()`, `load_reset_db_first_boot_module()`, `load_script_module()`, `seed_org_workspace_admin()` |
| `tests/unit/fakes/in_memory_stores.py` | In-memory test fakes for unit tests (`tests/unit/fakes/`, AD-19, Story 3.2a). | `DeterministicClockFake`, `InMemoryObjectStorageFake`, `InMemoryOutboxRelay`, `InMemorySandboxFake` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |

**Always:**
- `INV-1`: Preserve `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` DAG (`lint-imports` = 0, import `list_workspace_datasources_from_postgres18` from public `orcia_core.bootstrap`, zero new deps outside `ARCHITECTURE-SPINE.md`), all production files `<= 400 L`.
- `INV-3`: Zero-embedding resilience (`AD-24.6`): both `SPEED_1_FAST` context assembly and `_rag_search` return authorized repo doc hits with `0` active embedding models via `build_websearch_or_query` + `execute_lexical_only_bm25_search`.
- `INV-4`: Strict tenant, RBAC & URI boundary (`AD-06`, `AD-14`, `AD-21`, `AD-25`): `candidate == base or candidate.startswith(base + "/")`, fail-closed on DB error or unknown workspace, `reader_allowed_source_uris` stays banned, `< 50 ms` `SPEED_1_FAST` pre-turn budget preserved.
- `INV-6`: Single Canonical Layer (`tests/security/` for URI auth/precedence matrix; zero `tests/unit/` mirrors), `L1a` + `L2` PG18 (`SharedIntegrationTopology`), `diff-cover >= 80%`, Tier-1 branch `>= 80%`, `mutmut >= 75%` on changed security/Tier-1 targets, `thorough` review (`arch-orcia`, `edge-case-hunter`, `verification-gap`).

**Never:**
- Alter `SPEED_1_FAST` tool-free execution path (`AD-25`), `PermissionBrokerService` matching for unattached URIs, cross-workspace non-enumerable `403`/`404` isolation (`AD-14`), or `evaluator.py` (`398 L`).
- Reach into Story `4` (`GitNexusMcpHttpProvider`, `PgAstFallbackCodegraphProvider`, `codegraph_*` tools) or Story `5` (`POLLING_24H` sweep).

### 1.3 Acceptance Criteria
- REQ-10: WHEN `filter_allowed_source_uris_with_evaluator` evaluates candidate URIs for an active workspace, it shall allow exact base and `/...` subpaths of non-paused `workspace_datasources` prefixes and deny prefix-confusion, `..`/encoded traversal, userinfo, query, fragment, paused, and cross-workspace URIs.
- REQ-11: IF a candidate matches a Catalog ACL denial (exact, canonical, or base URI), `confidential://` scheme, `CONFIDENTIAL_RESTRICTED` non-member restriction, or `READ_ONLY_OBSERVER` caller/header, THEN authorization shall deny it despite datasource prefix match and `EvidenceTable` shall exclude it.
- REQ-12 / OKR-3: WHEN `"a quoi sert ORCIA"` runs in `Standard` mode (`SPEED_1_FAST`, `< 50 ms` warm assembly) or `_rag_search` (`kb.search`) on `ws-orcia` with an indexed Git repository, THEN `[S1]` citing `https://github.com/romles/ORCIA/blob/<sha>/README.md` is returned alongside `[G*]` ontology items both with and without an active embedding model.

- **Ticket `verify`**: Unit security matrices and PG18 `Standard` turn-assembly tests confirm `[S*]` citations on repo docs, rejection of path-traversal/prefix-spoofed URIs, and zero-embedding `kb.search` parity.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-10 | Canonical workspace prefix allow | Active `ws-orcia` attaches `https://github.com/romles/ORCIA.git`; candidates: exact base, trailing `/`, `HTTPS://GITHUB.COM:443/.../README.md`, `/blob/<sha>/README.md` | Exact base and bounded `/...` subpaths allowed; `EvidenceTable` cites `[S1]` | Invalid/unattached URIs fail closed (`False`) |
| REQ-10 | Prefix confusion & smuggling deny | Candidates: `.../ORCIA-evil/README.md`, `.../ORCIA/../secret`, `%2e%2e` / `%252e%252e`, `\..\`, `user:pass@github.com/...`, `?next=evil`, `#frag`, `http://` or `:8443`, paused (`PAUSED_REFERENT_RENEWAL_REQUIRED`) or other-workspace datasource | All denied (`frozenset()` excludes them) | Malformed ports/control chars/DB load errors fail closed without raising |
| REQ-11 | Security precedence deny-wins | Attached datasource matches candidate, PLUS explicit Catalog ACL deny (`can_read_source=False` on exact, canonical, or base URI), `confidential://` scheme, `CONFIDENTIAL_RESTRICTED` non-member, or `READ_ONLY_OBSERVER` caller/header | Deny wins over datasource prefix; `EvidenceTable` excludes URI and leaks zero snippets; observer still keeps workspace blackboard | `OrciaDomainError` from `evaluate_catalog_resource` denies URI |
| REQ-12 | `_rag_search` lexical BM25 parity | `emb_port is None` or `embed_query` raises `NoActiveEmbeddingModelError`; query `"a quoi sert ORCIA"` | Calls `search_hybrid_rrf(query_text=build_websearch_or_query(query), query_embedding=None)` and authorizes hits via `prepare_server_source_uri_authorizer` | `RagReindexInProgressError` or empty query returns `[]` |

- **Canonicalizer split:** Isolating pure URI canonicalization in `_source_uri_canonicalizer.py` keeps `_assistant_guards.py` well under `400 L` and gives `mutmut` a clean security-critical target without touching `evaluator.py` (`398 L`).
- **Catalog ACL precedence without private access:** Check `evaluator.get_catalog_acl_by_uri(...)` on raw `uri`, canonical `uri`, and matching raw/canonical datasource base URIs so repo-root ACL denials override prefix authorization without touching `evaluator._catalog_acls`.
- **Fail-closed unknown workspace:** When `evaluator.get_workspace(workspace_id)` is `None` or `resolve_workspace_access` is `None`, never grant `workspace_datasource_uris`; preserve existing unit test compatibility when `evaluator` is a minimal stub (e.g. `test_accostage_and_backfill_optimizations.py`).
- **Legacy test alignment:** `tests/unit/test_story_26_6b_security_and_composition_root.py:1145-1155` previously stubbed `_build_sql_rag_repo` to `object()` assuming early `return []` when `emb_port is None`; update that assertion to verify `REQ-12` lexical fallback (`query_embedding=None`).
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py` -- cache one-time schema DDL per `AsyncEngine` (`WeakSet`, `TypeError`-safe), use `engine.connect()` on read, and add `LEFT JOIN enterprise_connectors` `COALESCE(NULLIF(BTRIM(ds.uri), ''), ec.base_url, '')` fallback in `list_workspace_datasources_from_postgres18` (leaving `_SELECT_DATASOURCES_SQL` untouched, `<= 400 L`) -- `REQ-10`, `REQ-12` (`< 50 ms` budget).
- [x] `tests/security/test_workspace_datasource_uri_authorization_matrix.py`, `tests/unit/test_rag_zero_embedding_and_assistant_decoupling.py`, `tests/unit/test_story_26_6b_security_and_composition_root.py` (align L1145-1155), `tests/integration/api/test_workspace_datasource_uri_auth_and_rag_parity_postgres18.py` -- implement `AD-17` matrix -- `INV-6`, `OKR-3`.

### 2.3 Backend API, Security & Contracts
- [x] `apps/api/src/orcia_api/dependencies/_source_uri_canonicalizer.py` -- implement canonical URI normalizer, `confidential://` detector, and bounded prefix matcher -- `REQ-10`, `REQ-11`, `INV-1`, `INV-4`.
- [x] `apps/api/src/orcia_api/dependencies/_assistant_guards.py` -- wire parallel datasource prefix loading (excluding `PAUSED_REFERENT_RENEWAL_REQUIRED` and other workspaces) in `prepare_server_source_uri_authorizer` and enforce strict deny-wins precedence in `filter_allowed_source_uris_with_evaluator` -- `REQ-10`, `REQ-11`, `INV-4`.
- [x] `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py` -- add `build_websearch_or_query` lexical BM25 fallback and active model ID propagation in `_rag_search` -- `REQ-12`, `INV-3`.

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target Files | Scope & Assertions |
| :--- | :--- | :--- | :--- |
| `L1a` Unit | `Extend` | `tests/unit/test_rag_zero_embedding_and_assistant_decoupling.py`; align `tests/unit/test_story_26_6b_security_and_composition_root.py` | `_rag_search` lexical BM25 fallback (`emb_port=None` & `NoActiveEmbeddingModelError`) using `build_websearch_or_query`, active embedding model ID propagation, `RagReindexInProgressError` -> `[]`, observer filtering, `prepare_server_source_uri_authorizer` DB-error fail-closed & headerless stub compatibility. |
| `L1b` Contract | `N/A` | `—` | No HTTP route, OpenAPI schema, or SSE event contract changes (`reader_allowed_source_uris` remains absent from `AssistantTurnCreateRequest`). |
| `L2` Integration (`SharedIntegrationTopology` PG18) | `Create` | `tests/integration/api/test_workspace_datasource_uri_auth_and_rag_parity_postgres18.py` | Real PG18 `ws-orcia` + `ws-other`, attached active (incl. blank `ds.uri` falling back to `enterprise_connectors.base_url`) + `PAUSED_REFERENT_RENEWAL_REQUIRED` datasources, indexed `README.md` + ontology `[G1]`, `assemble_real_workspace_context_for_turn_async` (`SPEED_1_FAST`, warm `< 50 ms` check) & `_rag_search` with `0` and active `FakeDeterministicEmbeddingAdapter`, plus Catalog ACL deny, `confidential://`, `CONFIDENTIAL_RESTRICTED`, and `READ_ONLY_OBSERVER` precedence. |
| `L3` Component / UI | `N/A` | `—` | Backend authorization & RAG parity only; zero frontend edits. |
| `L4` Eval / LLM | `N/A` | `—` | Zero LLM prompts or turn-engine orchestration edits (`$0` LLM tests). |
| `Security` | `Create` | `tests/security/test_workspace_datasource_uri_authorization_matrix.py` | Single Canonical Layer for `REQ-10` canonicalization/prefix-confusion/traversal/userinfo/query/fragment/paused/cross-workspace matrix and `REQ-11` Catalog ACL deny, `confidential://`, `CONFIDENTIAL_RESTRICTED`, `READ_ONLY_OBSERVER`, `AD-25` banned `reader_allowed_source_uris`, and unattached broker preservation. |
| `L5` E2E | `N/A` | `—` | Covered end-to-end across PG18 datasource queries, RAG SQL, authorizer, and `EvidenceTable` in `L2`; Playwright E2E out of Story 3 scope. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/api/src/orcia_api/dependencies/_assistant_guards.py` | Modified | `+145 / -22` |
| `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py` | Modified | `+24 / -5` |
| `apps/api/src/orcia_api/dependencies/_source_uri_canonicalizer.py` | Created | `+128 / -0` |
| `docs/implementation-artifacts/bmad/deferred-work.md` | Modified | `+6 / -0` |
| `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-workspace-datasource-uri-authorization-and-rag-parity-plan.md` | Created | `+136 / -0` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_workspace_datasources_queries.py` | Modified | `+26 / -10` |
| `tests/integration/api/_pg18_story_26_5_helpers.py` | Modified | `+8 / -5` |
| `tests/integration/api/test_workspace_datasource_uri_auth_and_rag_parity_postgres18.py` | Created | `+449 / -0` |
| `tests/security/test_workspace_datasource_uri_authorization_matrix.py` | Created | `+701 / -0` |
| `tests/unit/test_rag_zero_embedding_and_assistant_decoupling.py` | Modified | `+171 / -0` |
| `tests/unit/test_story_26_6b_security_and_composition_root.py` | Modified | `+68 / -14` |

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
- **Mutation Testing (`mutmut`)**: `PASS` (2 target(s), score `78.08%`, killed=`456`, survived=`128`, suspicious=`0`)

| Package | Only Mutate | Killed | Survived | Suspicious | Score | Status |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `apps/api` | `src/orcia_api/dependencies/_source_uri_canonicalizer.py` | 122 | 23 | 0 | 84.14% | `PASS` |
| `apps/api` | `src/orcia_api/dependencies/_assistant_guards.py` | 334 | 105 | 0 | 76.08% | `PASS` |

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+2` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
tests/integration/api/_pg18_story_26_5_helpers.py  |  13 +-
 ...atasource_uri_auth_and_rag_parity_postgres18.py | 449 +++++++++++++
 ...orkspace_datasource_uri_authorization_matrix.py | 701 +++++++++++++++++++++
 ..._rag_zero_embedding_and_assistant_decoupling.py | 171 +++++
 ...st_story_26_6b_security_and_composition_root.py |  82 ++-
 5 files changed, 1397 insertions(+), 19 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.60 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 8.59 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.21 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.53 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.62 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.87 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.22 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.99 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |
| `coverage-gate` | `PASS` | 0 | 0.33 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/agent_check_lib/coverage_gate.…` |
| `diff-cover` | `PASS` | 0 | 0.35 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m diff_cover.diff_cover_tool /home/ro…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `67,079,385` / `27,074,059` |
| Weighted Cost / Pro Share | `12,472,515.90` units / `10.1%` |
| Cache Hit / Duplicate `read_file` Rate | `95.5%` / `11.9%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `173ab54a-3bb7-4a65-ab26-3932ad5a0eee, 317704d0-503c-4da9-9444-7c0f35721daf, 478fc087-1a4a-4e76-b4e5-db6376dbc81e, 71ec7fc3-80ae-4e0e-abe3-3…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 186 | 54,862,250 | 96.5% | 130,097 | 7,708,427.50 | 61.8% |
| `gemini-4-hydrogen-tiered-high` | 31 | 2,547,785 | 86.1% | 64,509 | 831,086.90 | 6.7% |
| `gemini-4-hydrogen-tiered-xhigh` | 16 | 1,458,672 | 90.3% | 36,623 | 1,257,351.00 | 10.1% |
| `gemini-4-neon-high` | 56 | 8,210,678 | 92.0% | 93,496 | 2,675,650.50 | 21.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 38 | 11,540,131 |
| `other_tool` | 19 | 5,038,750 |
| `read_docs` | 4 | 597,967 |
| `read_src` | 67 | 10,418,254 |
| `read_test` | 36 | 5,438,193 |
| `run_test_or_check` | 48 | 14,069,410 |
| `shell_explore` | 42 | 11,340,896 |
| `write_docs` | 1 | 290,403 |
| `write_src` | 6 | 778,925 |
| `write_test` | 28 | 7,566,456 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
| Lens | Location | Verdict | Route | Evidence |
|---|---|---|---|---|
| `edge-case-hunter` | `_assistant_guards.py:222-227` | `low` | `patch` | `evaluator.get_catalog_acl_by_uri` uses exact equality (`evaluator.py:115`), so trailing-slash ACL variants like `.../ORCIA/` missed lookup; added `f"{b}/"` lookup keys via public `get_catalog_acl_by_uri` without touching `_catalog_acls`. |
| `edge-case-hunter` | `_assistant_guards.py:213-215` | `medium` | `patch` | Raw `uri.startswith("orcia://blackboard/...")` allowed `..`/query/fragment after prefix even when `canonical_uri is None`; switched `is_blackboard` to check `canonical_uri is not None` and `canonical_uri.startswith(...)`. |
| `edge-case-hunter` | `_assistant_tools_helpers.py:144-153` | `low` | `patch` | `scope-global` or unmapped slug passed non-UUID to `CAST(:workspace_id AS uuid)`; added `UUID(target_ws)` validation returning `[]` on `ValueError`. |
| `edge-case-hunter` | `_assistant_tools_helpers.py:134-143` | `low` | `patch` | Empty `embed_query()` result `[]` produced zero-padded vector instead of `None`; guarded `tuple(raw_vec) if raw_vec else None`. |
| `edge-case-hunter` | `sql_workspace_datasources_queries.py:278-282` | `low` | `patch` | Blank `ds.uri` joined disabled connectors; added `AND ec.enabled = TRUE` to `LEFT JOIN enterprise_connectors`. |
| `edge-case-hunter` | `sql_workspace_datasources_queries.py:286-295` | `low` | `reject` | Concurrent cold DDL on unmigrated engine is unlikely on Alembic-migrated PG18 DBs and `WeakKeyDictionary`/lock adds complexity near `400 L` cap (`397 L`). |
| `arch-orcia` | `_assistant_guards.py:223-235` | `low` | `defer` | Subpath Catalog ACL prefix matching requires `evaluator.py` (`398 L`, frozen by intent) or `_catalog_acls` private access; trailing-slash public lookup patched above. |
| `arch-orcia` | `_assistant_guards.py:191-199,250-266` | `low` | `reject` | `ws is None` still allows `is_blackboard`/`broker` intentionally to preserve minimal legacy unit-test stubs while forcing `effective_ds_uris = ()`. |
| `arch-orcia` | `sql_workspace_datasources_queries.py:297-309,343-368` | `low` | `defer` | Single-row `get_workspace_datasource_from_postgres18` is pre-existing/unmodified and unused by assistant auth; deferred outside Story 3. |
| `arch-orcia` | `_assistant_tools_helpers.py:156-171` & `_source_uri_canonicalizer.py:48` | `false` | `reject` | Redundant `_rag_search` observer check is already masked by `authorizer` (which checks role/roles/header), and rejecting `@`/userinfo is required by `REQ-10`. |
| `verification-gap` | `_assistant_guards.py:228-230` | `high` | `patch` | Pre-verified gap: `READ_ONLY_OBSERVER` precedence over `can_read_source=True` Catalog ACL had no test; extended security matrix with `CatalogAclEntry(can_read_source=True)`. |
| `verification-gap` | `_assistant_guards.py:222-248` | `high` | `patch` | Pre-verified gap: overlapping exact allow + base deny ACLs had no test; added `test_overlapping_exact_allow_and_base_deny_acls_deny_wins`. |
