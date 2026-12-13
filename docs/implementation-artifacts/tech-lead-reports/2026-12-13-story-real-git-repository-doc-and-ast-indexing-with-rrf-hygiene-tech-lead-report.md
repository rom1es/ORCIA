---
date: 2026-12-13
story: "story-real-git-repository-doc-and-ast-indexing-with-rrf-hygiene"
domain: "Worker / RAG Git Indexing & RRF Hygiene (feature)"
summary: "Fix `engine=None` in `codegraph_indexer_actor`, extract repository Markdown (`DOC_PARENT_CHILD`) and AST (`CODE_AST_GRAPH`) with incremental pruning, exclude `PARENT` from re-indexing, pre-filter RRF…"
status: built
route: dispatch
baseline_commit: "fc499a0526fea1d75d985b7ff5efb14dddf3eaf5" # pragma: allowlist secret
review_loop_iteration: 1
---

# story-real-git-repository-doc-and-ast-indexing-with-rrf-hygiene — Real Git Repository Doc and AST Indexing with RRF Hygiene

- **Date**: 2026-12-13
- **Story / Sprint Key**: `story-real-git-repository-doc-and-ast-indexing-with-rrf-hygiene`
- **Capability(ies)**: `REQ-05`, `REQ-06`, `REQ-07`, `REQ-08`, `REQ-09`
- **Author / Context**: Fix `engine=None` in `codegraph_indexer_actor`, extract repository Markdown (`DOC_PARENT_CHILD`) and AST (`CODE_AST_GRAPH`) with incremental pruning, exclude `PARENT` from re-indexing, pre-filter RRF CTEs, and decouple `freshness_status` from sidecar `codegraph_status`. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** `REQ-05, REQ-06, REQ-07, REQ-08, REQ-09` | `INV-1, INV-2, INV-3, INV-6` | `OKR-2`

**Problem:** `codegraph_indexer_actor` executes with `engine=None` (purging graph dirs and writing `0` KB rows), `PARENT` chunks enter the RAG re-index queue, `_SQL_HYBRID_RRF_SEARCH` ranks `NULL`-embedding non-matching chunks into top-`k`, and worker finalization marks `codegraph_status='READY'` even when `gitnexus-mcp` is down.

**Approach:** Resolve PG18 `AsyncEngine`, `PassthroughVaultCipher`, and optional active GLOBAL `EmbeddingPort` in `codegraph_indexer_actor`; add bounded Markdown (`DOC_PARENT_CHILD`) + Python AST (`CODE_AST_GRAPH`) indexing with single-transaction PG18 stale pruning; exclude `PARENT` from reindex queries and pre-filter RRF vector/lexical CTEs; and decouple `freshness_status='SYNCED'` from truthful sidecar vs opt-in `pg_ast` `codegraph_status`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-13T16:48:10Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/tickets/story-real-git-repository-doc-and-ast-indexing-with-rrf-hygiene.md`
- **Story ID**: `story-real-git-repository-doc-and-ast-indexing-with-rrf-hygiene`
- **Targets**: `6` | **Query tokens**: `and, ast, doc, git, hygiene, indexing, real, repository, req, rrf, with`
- **Scope Ceiling**: `6/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `apps/worker/src/orcia_worker/codegraph_indexer.py` (`379` L, bounded-read required (>200 L)): 7 symbol(s)
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` (`393` L, bounded-read required (>200 L)): 6 symbol(s)
- `packages/orcia-core/src/orcia_core/rag/_git_ast_indexer.py` (`133` L, compact): 1 symbol(s)
- `packages/orcia-core/src/orcia_core/rag/_internal/sql_hybrid_search_helpers.py` (`229` L, bounded-read required (>200 L)): 4 symbol(s)
- `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py` (`153` L, compact): 4 symbol(s)
- `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py` (`256` L, bounded-read required (>200 L)): 10 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:60-68` | `class CodegraphIndexExecutionResult` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:71-93` | `def resolve_confined_graph_dir` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:96-119` | `def purge_confined_graph_dir` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:122-152` | `async def _resolve_git_credentials` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:155-328` | `async def execute_codegraph_index_job_async` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:331-354` | `def execute_codegraph_index_job` |
| `apps/worker/src/orcia_worker/codegraph_indexer.py:358-379` | `def codegraph_indexer_actor` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:29-51` | `class DatasourceWebhookContext` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:54-121` | `async def get_datasource_webhook_context_from_postgres18` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:124-210` | `async def record_webhook_delivery_and_outbox` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:213-255` | `async def update_datasource_freshness_state` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:258-343` | `async def resolve_codegraph_indexer_token` |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py:346-393` | `async def resolve_codegraph_ssh_private_key` |
| `packages/orcia-core/src/orcia_core/rag/_git_ast_indexer.py:14-133` | `def index_git_ast_and_code_graph_impl` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_hybrid_search_helpers.py:19-22` | `def format_halfvec_literal` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_hybrid_search_helpers.py:25-52` | `def rows_to_hybrid_hits` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_hybrid_search_helpers.py:55-136` | `async def execute_lexical_only_bm25_search` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_hybrid_search_helpers.py:139-221` | `async def execute_tripartite_traversal` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py:16-17` | `def _format_halfvec` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py:20-50` | `async def fetch_unindexed_chunks_batch_pg18` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py:53-105` | `async def update_chunks_embedding_batch_pg18` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py:108-153` | `async def queue_pending_ingestion_pg18` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:115-253` | `class SqlHybridRagRepository` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:122-124` | `SqlHybridRagRepository.format_halfvec_literal` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:126-187` | `SqlHybridRagRepository.search_hybrid_rrf` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:189-200` | `SqlHybridRagRepository.traverse_tripartite_neighborhood` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:202-208` | `SqlHybridRagRepository.list_documents_pg` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:210-216` | `SqlHybridRagRepository.list_tripartite_edges_pg` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:218-224` | `SqlHybridRagRepository.list_stale_alerts_pg` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:226-241` | `SqlHybridRagRepository.upsert_document_bundle_pg` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:243-247` | `SqlHybridRagRepository.upsert_tripartite_edges_pg` |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py:249-253` | `SqlHybridRagRepository.upsert_stale_alert_pg` |

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L92, `test_can_manage_workspace_codegraph_matrix`:L209, `test_codegraph_read_span_anti_path_traversal`:L242, `test_codegraph_read_span_bounds_validation`:L259 (+3)] *(via reverse_import:orcia_api.routers.datasource_webhooks, reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via reverse_import:tests.unit.fakes, router_prefix:apps/api/src/orcia_api/routers/_auth_session_routes.py)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via reverse_import:tests.security._routes_hardening_cases, reverse_import:tests.security._routes_hardening_fixtures)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.pack_import_deps, reverse_import:tests.security._packs_red_team_fixtures)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_4_observer_and_rbac_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_20_1_delegation_and_audit_isolation.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/catalog.py, router_prefix:apps/api/src/orcia_api/routers/enterprise_connectors.py)*
- `tests/security/test_api_security_baseline.py` [canonical; parametrize: `test_observer_persona_claire_is_rejected_on_mutation_endpoints`:L85, `test_ssrf_blocked_on_auth_settings_test_oidc_and_smtp_connector`:L208, `test_non_platform_admin_and_observer_cannot_read_or_mutate_auth_settings`:L248] *(via reverse_import:tests.unit.fakes, router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py)*
- `tests/security/test_secret_pii_telemetry_redaction_matrix.py` [canonical; parametrize: `test_secret_canary_redacted_across_logs_otel_outbox_and_sse`:L77, `test_pii_canary_redacted_across_logs_otel_outbox_and_sse_preserving_actor_email`:L148] *(via reverse_import:orcia_worker, router_prefix:apps/api/src/orcia_api/routers/agents_and_skills.py)*
- `tests/security/test_ssrf_policy_matrix.py` [canonical; parametrize: `test_llm_ssrf_guard_blocks_dangerous_endpoints`:L89, `test_llm_ssrf_guard_allows_legitimate_endpoints`:L124, `test_remote_bench_ssrf_policy_matrix`:L154, `test_connector_base_url_ssrf_blocks_unsafe_targets`:L182 (+5)] *(via reverse_import:orcia_api.routers.assistant_llm_bridge, reverse_import:orcia_core.rag.adapters.embedding_httpx)*
- `tests/security/test_story_22_1_security_guards.py` [legacy-story-file] *(via reverse_import:tests.unit.fakes, router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py)*
- `tests/security/test_story_22_2_security_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_22_3_security_guards.py` [legacy-story-file] *(via reverse_import:tests.unit.fakes, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/security/test_story_25_1_personal_workspace_isolation.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_25_4_ai_models_rbac_isolation.py` [legacy-story-file] *(via reverse_import:tests.unit.fakes, reverse_import:tests.unit.fakes.in_memory_reindex)*
- `tests/security/test_story_26_10_assistant_security_redteam.py` [legacy-story-file; parametrize: `test_redteam_empty_evidence_turn_engine_scrubs_fabricated_uris_and_empty_sha256`:L325, `test_redteam_draft_agent_cannot_be_invoked_or_exposed_bilingual`:L351] *(via reverse_import:orcia_core.orchestration.assistant_turn_engine, reverse_import:tests.unit.fakes)*
- `tests/security/test_story_26_1_assistant_security_hardening.py` [legacy-story-file; parametrize: `test_cross_workspace_idor_rejected_for_uuid_and_slug`:L146] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_26_1_review_hardening.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies._assistant_guards, reverse_import:orcia_api.routers.assistant_llm_prompts)*
- *(+8 more)*
##### Unit (`tests/unit/`)
- `tests/unit/connectors/test_git_deploy_key_and_probe.py` [canonical] *(via reverse_import:orcia_api.routers._git_connector_probe_routes, reverse_import:orcia_api.routers.enterprise_connectors)*
- `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py` [canonical; parametrize: `test_shallow_clone_public_https_argv_env_and_sha`:L71] *(via reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness, reverse_import:orcia_worker)*
- `tests/unit/test_dramatiq_plumbing_and_indexing_worker.py` [canonical] *(via reverse_import:orcia_api.routers.workspace_datasources, reverse_import:orcia_api.schemas)*
- `tests/unit/test_rag_reindexing_and_blocking.py` [canonical] *(via reverse_import:orcia_api.routers._ai_models_reindex_helpers, reverse_import:orcia_core.rag)*
- `tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.auth, reverse_import:tests.unit.fakes)*
- `tests/unit/test_story_26_2_prompt_builder_and_ast_guards.py` [legacy-story-file] *(via reverse_import:tests.unit.fakes, router_prefix:apps/api/src/orcia_api/routers/agents_and_skills.py)*
- `tests/unit/test_story_26_5_real_context_and_budget.py` [legacy-story-file] *(via reverse_import:orcia_core.orchestration.assistant_evidence_table, reverse_import:orcia_core.rag)*
- `tests/unit/infra/test_story_18_4_docker_compose_gitnexus_isolation.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/unit/packs/test_soft_pack_activation_and_preflight.py` [canonical] *(via reverse_import:orcia_api.routers._workspace_packs_guards, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/unit/packs/test_story_31_1_codec_synthesis_and_seeder.py` [legacy-story-file; parametrize: `test_apm_codec_rejects_malformed_manifests_frontmatter_and_vectors`:L95] *(via reverse_import:orcia_core.bootstrap.seeder, router_prefix:apps/api/src/orcia_api/routers/agents_and_skills.py)*
- `tests/unit/packs/test_story_31_1_security_and_starlark_dos.py` [legacy-story-file; parametrize: `test_apm_codec_rejects_unsafe_starlark_ast`:L69] *(via reverse_import:orcia_api.errors, reverse_import:orcia_api.errors._registry_classes)*
- `tests/unit/packs/test_story_31_3_ontology_and_autocomplete.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/unit/packs/test_story_31_4_slot_guard_and_errors.py` [legacy-story-file] *(via reverse_import:orcia_api.errors, reverse_import:orcia_api.errors.registry)*
- `tests/unit/packs/test_story_31_5_delete_rbac_and_legacy_export.py` [legacy-story-file] *(via reverse_import:orcia_api.routers._entity_delete_rbac, reverse_import:tests.unit.fakes)*
- `tests/unit/test_accostage_and_backfill_optimizations.py` [canonical] *(via reverse_import:orcia_api.dependencies._assistant_guards, reverse_import:orcia_api.routers.e2e_test_hooks)*
- `tests/unit/test_agents_and_skills_router_and_service.py` [canonical] *(via reverse_import:tests.unit.fakes, router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py)*
- `tests/unit/test_ai_model_delete_guards_and_mutations.py` [canonical] *(via reverse_import:orcia_core.orchestration._internal.sql_ai_model_mutations)*
- `tests/unit/test_assistant_llm_resolver_and_rag_guards.py` [canonical] *(via reverse_import:orcia_api.dependencies._rag_availability_guards, reverse_import:orcia_api.dependencies.orchestration_and_settings)*
- `tests/unit/test_assistant_locale_and_tool_loop_i18n.py` [canonical; parametrize: `test_outbox_locale_messages_all_events_fr_and_en`:L232] *(via reverse_import:orcia_api.routers._assistant_turn_producer, reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop)*
- *(+167 more)*
##### Contract & Evals
- `tests/evals/test_assistant_and_ontology_evals.py` [canonical; parametrize: `test_golden_assistant_and_ontology_case`:L73] *(via reverse_import:orcia_core.orchestration.assistant_agent, reverse_import:orcia_core.rag)*
- `tests/evals/test_citations_golden_dataset.py` [canonical; parametrize: `test_golden_case_keeps_valid_and_strips_phantom_citations`:L72] *(via reverse_import:orcia_core.orchestration.assistant_turn_engine, reverse_import:tests.unit.fakes)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop, reverse_import:orcia_core.orchestration.assistant_turn_engine)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts, reverse_import:orcia_core.orchestration.assistant_governance)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.rag, reverse_import:orcia_core.rag._internal)*
- `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` [legacy-story-file; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py, router_prefix:apps/api/src/orcia_api/routers/_assistant_thread_messages_routes.py)*
- `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` [legacy-story-file; standalone-container] *(via query-match)*
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, router_prefix:apps/api/src/orcia_api/routers/_git_connector_probe_routes.py)*
- `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.bootstrap._internal.sql_datasource_freshness, reverse_import:orcia_worker)*
- `tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.bootstrap._internal.sql_workspace_datasources_mutations, reverse_import:orcia_core.rag)*
- `tests/integration/api/test_story_20_1_org_delegation_and_audit_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, router_prefix:apps/api/src/orcia_api/routers/audit_ledger.py)*
- `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._assistant_turn_producer, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_worker)*
- `tests/integration/test_story_10_2_redis_prompt_cache_and_outbox.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.orchestration.assistant_three_speed_router, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/integration/api/test_dbos_return_loops_and_claim_check.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py, router_prefix:apps/api/src/orcia_api/routers/_workflows_delete_routes.py)*
- `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/catalog.py, router_prefix:apps/api/src/orcia_api/routers/enterprise_connectors.py)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/catalog.py, router_prefix:apps/api/src/orcia_api/routers/enterprise_connectors.py)*
- `tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py` [legacy-story-file; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_auth_session_routes.py, router_prefix:apps/api/src/orcia_api/routers/auth.py)*
- `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py, router_prefix:apps/api/src/orcia_api/routers/_git_connector_probe_routes.py)*
- `tests/integration/api/test_story_20_3_user_preferences_and_mcp_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/catalog.py, router_prefix:apps/api/src/orcia_api/routers/enterprise_connectors.py)*
- `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py, router_prefix:apps/api/src/orcia_api/routers/agents_and_skills.py)*
- `tests/integration/api/test_story_25_5_assistant_chat_only_and_rag_guard_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/api/test_story_26_4b_pg18_threads_and_sharing.py` [legacy-story-file; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_thread_messages_routes.py, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- *(+79 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` *(query-match)*
- `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` *(query-match)*
- `apps/web/src/__tests__/story-19-3-ai-models-real-connection-test-and-no-dead-buttons.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-19-7-reindexing-banner-hub-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-guided-git-sources-onboarding-and-unified-health.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/status-badge-and-anti-lastpass-inputs.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/story-24-4-css-modals-contrast-and-tabs.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-011` | Incremental differentiated indexing and tripartite Confluence↔Jira↔Gi… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-054` | Connector Hub (Git, Jira, Confluence, SMTP_MAIL) and secret management | feature | live | runtime | UJ-15 | 1 |
| `CAP-074` | Real LLM wiring and multi-provider SSE streaming ('Send to My Assista… | feature | live | runtime | UJ-17 | 1 |
| `CAP-076` | Provider-agnostic async LLM refactoring and real SSE streaming; Gemin… | feature | live | runtime | UJ-17 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 1 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `tests/unit/fakes/test_app_helpers.py` | Canonical shared unit-test app, lifespan, and cached repo AST/file index helpers. | `RepoSourceIndex`, `create_seeded_test_app()`, `ensure_seeded_test_app()`, `get_repo_source_index()`, `reset_seeded_test_app_state()`, `run_with_lifespan()`, `use_cassette_llm()` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `tests/conftest.py` | Global pytest configuration defaulting `ORCIA_ENV` to `"test"` and shared read-only app. | `_enforce_fast_suite_module_env_hermeticity [@fixture(module)]`, `_enforce_fast_suite_socket_hermeticity [@fixture]`, `_isolate_seeded_test_app_state [@fixture]`, `pytest_collection_finish()`, `pytest_collection_modifyitems()`, `seeded_test_app [@fixture(session)]`, `shared_openapi_schema [@fixture(session)]`, `shared_readonly_fastapi_app [@fixture(session)]` |
| `tests/integration/_shared_pg18_seeds_fixture.py` | Typed PG18 seed and Day-0 reset module helpers for Layer 2 integration tests. | `ActivatedPackSlotsResult`, `SeededWorkspaceAdmin`, `activate_pack_with_slots()`, `load_reset_db_first_boot_module()`, `load_script_module()`, `seed_org_workspace_admin()` |
| `tests/unit/conftest.py` | Shared unit-test fixtures with env neutralization and cached `RepoSourceIndex`. | `repo_source_index [@fixture(session)]` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |

**Always:**
- `INV-1`: Preserve `orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/worker` DAG (`lint-imports` = 0, no deps outside `ARCHITECTURE-SPINE.md`), files `<= 400 L`.
- `INV-2`: Decouple `freshness_status='SYNCED'` from `codegraph_status`; scrub PATs/SSH keys via `_scrub_secrets` in all logs and errors.
- `INV-3`: Zero fake SHA-256 vectors (`AD-24.7`); embed `DOC_PARENT_CHILD` `CHILD` chunks via active GLOBAL `EmbeddingPort` when configured, else persist `embedding=NULL` (`AD-24.6`); `$0` LLM cost on sync (`AD-08`).
- `INV-6`: Pass `L1a` unit, `L2` PG18 `SharedIntegrationTopology`, `diff-cover >= 80%`, `lint-imports` = 0, `thorough` review (T-D3 `risk: high`).
- When `codegraph_enabled=False`, purge `${GITNEXUS_STORAGE_ROOT}/${ws}/${ds}` and use an ephemeral `TemporaryDirectory()` clone for `SOURCE_CODE` doc/AST indexing without retaining graph dirs.

**Never:**
- Alter `resolve_confined_graph_dir`/`purge_confined_graph_dir` anti-traversal checks, `index_runner` test injection hook, or `git_transport.py` anti-SSRF guards.
- Reach into Story `3` (URI auth / `_rag_search`), Story `4` (`GitNexusMcpHttpProvider` / `PgAstFallbackCodegraphProvider` / `codegraph_*` tools), or Story `5` (`POLLING_24H` sweep).

### 1.3 Acceptance Criteria
- OKR-2: Executing `execute_codegraph_index_job_async` / `codegraph_indexer_actor` against a real bare Git repo populates `kb_documents`, `kb_chunks` (`PARENT`/`CHILD`/`AST_SYMBOL`), and `code_graph_edges` in PG18, prunes deleted files and legacy stubs on re-sync, excludes `PARENT` from reindex, prevents `NULL`-vector RRF crowding, sets `freshness_status='SYNCED'`, and truthfully marks `codegraph_status='ERROR'` (`CODEGRAPH_SIDECAR_UNAVAILABLE`) when `gitnexus-mcp` is unavailable unless `CODEGRAPH_PROVIDER=pg_ast` is set.

- **Ticket `verify`**: Worker unit and PG18 integration tests confirm real shallow-clone Markdown/AST extraction, stale pruning, `PARENT` exclusion, pre-filtered RRF ranking, and honest `ERROR` vs opt-in `pg_ast` `READY` status.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-05 | Actor resource lifecycle | `codegraph_indexer_actor` w/ `DATABASE_URL` & optional GLOBAL embedding model | Resolves `AsyncEngine`, `PassthroughVaultCipher` (`ORCIA_PASSTHROUGH_MASTER_KEY`), optional `EmbeddingPort`; never hits `engine is None` purge branch | Disposes `AsyncEngine` and closes owned `httpx.AsyncClient` in `finally` on success or exception |
| REQ-06 | Git doc + AST extraction | Bare repo with `README.md`, `docs/*.md`, `.py`, symlinks, binary, `>256 KB` file | Persists `DOC_PARENT_CHILD` (`1 PARENT` `embedding=NULL` + `N CHILD`, embedded if active else `NULL`) + `AST_SYMBOL` + `code_graph_edges` | Skips symlinks, binaries, `.git`/venv/`node_modules`, and `>256 KB` files; `codegraph_enabled=False` purges disk dir and indexes via ephemeral temp clone |
| REQ-07 | Re-sync pruning | Repo deletes a doc/code file, edits a `.py` symbol, and has legacy `doc-*` stub | Single PG18 transaction removes obsolete `kb_documents` (cascading `kb_chunks`), stale chunks on modified docs, and stale `code_graph_edges` | Multi-workspace `<=128`-char keys prevent `UNIQUE` truncation collisions; verbatim `source_repo_uri` preserves Story 1 `DELETE` parity |
| REQ-08 | Reindex & RRF hygiene | PG18 with `PARENT`, `CHILD`, and 50+ `NULL`-embedding non-matching `AST_SYMBOL` chunks | Reindex skips `PARENT` & `AST_SYMBOL` (count + batch); pre-filtered RRF CTEs return matching doc chunks without `NULL`-vector crowding | Model isolation preserved (`active_model_id`); empty `query_text` with vector still returns vector hits |
| REQ-09 | Decoupled sidecar status | `codegraph_enabled=True`: sidecar down vs healthy vs `CODEGRAPH_PROVIDER=pg_ast` | `freshness_status='SYNCED'` in all 3; `codegraph_status='ERROR'` (`CODEGRAPH_SIDECAR_UNAVAILABLE`) when down, `'READY'` only when healthy or `pg_ast` | Sidecar failure logs scrubbed warning and finalizes without raising/retry-looping |

- **Direct `engine=None` compatibility:** Keep `execute_codegraph_index_job_async(..., engine=None)` pure-purge behavior intact for unit callers (`test_execute_codegraph_index_job_pure_purge_without_db`); resolve `AsyncEngine` + `PassthroughVaultCipher` + optional `EmbeddingPort` in `codegraph_indexer_actor` (and via optional `database_url` parameter), disposing both `httpx.AsyncClient` and `AsyncEngine` in `finally`.
- **Embedding resilience (`AD-24.6`):** Resolve active GLOBAL embedding model via `get_active_global_embedding_model_pg18`; when absent (or when `engine` is a non-`AsyncEngine` unit stub), skip client creation and persist `CHILD` chunks with `embedding=NULL`. On transient `embed_texts` error during `SOURCE_CODE` doc indexing, log scrubbed warning and fall back to `embedding=NULL`.
- **Key uniqueness & Story 1 parity:** Include a deterministic 8-hex `sha256(datasource_id)` tag and bounded hash suffix (`<=128` chars) in `doc_key`/`chunk_key`/`edge_key` while keeping `edge-{alias}-{file_path}-` prefix for `HybridRagService`. Store normalized `repo_uri` (strip `/` and `.git`) in `kb_documents.source_uri` and verbatim `repo_uri` in `code_graph_edges.{source,target}_repo_uri` to match Story 1 `DELETE` cleanup.
- **Sidecar probe decoupling:** Keep `GitNexusMcpHttpProvider` untouched (Story 4). Use a minimal 3s JSON-RPC `healthcheck` probe in `_git_repo_rag_indexer.py` with injectable `sidecar_probe` hook; when `index_runner` is injected and `sidecar_probe is None`, treat sidecar as healthy to preserve existing `index_runner` unit hooks without sockets.
- **Bare Git repo L2 test without weakening SSRF:** Seed `datasource_uri="https://github.com/org/orcia-demo.git"` and inject a thin `git_runner` rewriting only that URL to the local bare repo path with real `git` subprocess execution (`GIT_ALLOW_PROTOCOL=file`).
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `packages/orcia-core/src/orcia_core/rag/_git_ast_indexer.py` + `packages/orcia-core/src/orcia_core/rag/_internal/sql_git_rag_prune.py` -- bounded collision-free keys, URI normalization, and atomic PG18 upsert/prune -- `REQ-06`, `REQ-07`, `INV-1`.
- [x] `packages/orcia-core/src/orcia_core/rag/_internal/{sql_reindex_chunks.py,sql_reindex_jobs.py,sql_repository.py}` -- exclude `PARENT` from reindex queries/counts and pre-filter RRF vector/lexical CTEs -- `REQ-08`.
- [x] `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_datasource_freshness.py` -- support explicit `codegraph_head_sha = NULL` clearing -- `REQ-06`, `REQ-09`.
- [x] `apps/worker/src/orcia_worker/{_git_repo_rag_indexer.py,_git_repo_runtime.py,codegraph_indexer.py}` -- worker PG18/cipher/optional `EmbeddingPort` bootstrap + `finally` cleanup, bounded repo Markdown/AST indexing, ephemeral `codegraph_enabled=False` clone, decoupled sidecar vs `pg_ast` status -- `REQ-05`, `REQ-06`, `REQ-07`, `REQ-09`, `INV-2`, `INV-3`.
- [x] `tests/unit/test_git_repo_rag_indexer_and_rrf_hygiene.py` + `tests/integration/api/test_git_repo_indexing_pruning_and_rrf_postgres18.py` + legacy alignments (`test_git_transport_and_codegraph_indexer.py`, `test_story_18_2_*`, `test_story_19_7_reindexing_and_blocking_postgres18.py`) -- implement `AD-17` matrix -- `INV-6`, `OKR-2`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target Files | Scope & Assertions |
| :--- | :--- | :--- | :--- |
| `L1a` Unit | `Create` | `tests/unit/test_git_repo_rag_indexer_and_rrf_hygiene.py`; align `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py`, `tests/unit/test_story_18_2_freshness_sha256_probe_and_codegraph_worker.py` | Actor engine/cipher/embedding resolution & `finally` cleanup (success + error); Markdown `DOC_PARENT_CHILD` chunking (with & without `EmbeddingPort`); `.py` AST, symlink/binary/`>256 KB` exclusions; `<=128`-char key disambiguation; `codegraph_enabled=False` purge + ephemeral temp clone; decoupled status matrix (`gitnexus` down -> `ERROR`/`CODEGRAPH_SIDECAR_UNAVAILABLE`, healthy -> `READY`, `pg_ast` -> `READY`). |
| `L1b` Contract | `N/A` | `—` | No HTTP route, OpenAPI schema, or SSE payload changes. |
| `L2` Integration (`SharedIntegrationTopology` PG18) | `Create` | `tests/integration/api/test_git_repo_indexing_pruning_and_rrf_postgres18.py`; align `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py`, `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` | Real bare Git repo (`README.md`, `docs/*.md`, `.py`) indexed with & without `FakeDeterministicEmbeddingAdapter`; commit v2 file deletion + legacy `doc-*` stub + stale `code_graph_edges` atomic pruning; `codegraph_enabled=False` purge + PG18 persistence; `fetch_unindexed_chunks_batch_pg18` & `create_or_replace_reindex_job_pg18` skipping `PARENT` & `AST_SYMBOL`; `search_hybrid_rrf` pre-filter preventing 50+ `NULL`-vector `AST_SYMBOL` chunks from outranking matching docs; `gitnexus` down vs `pg_ast` status matrix. |
| `L3` Component / UI | `N/A` | `—` | Backend worker & RAG SQL only; zero frontend edits. |
| `L4` Eval / LLM | `N/A` | `—` | Zero LLM prompts or turn-engine orchestration edits (`$0` LLM indexing). |
| `Security` | `N/A` | `—` | Existing anti-SSRF, path-confinement, tenant isolation, and secret-scrubbing guards preserved (`tests/security/` unchanged). |
| `L5` E2E | `N/A` | `—` | Covered at worker + real Git + PG18 boundary in `L2`; Playwright E2E out of Story 2 scope. |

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
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.94 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 8.04 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.29 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.02 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.60 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.05 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.22 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.06 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |
| `coverage-gate` | `PASS` | 0 | 0.41 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python scripts/agent_check_lib/coverage_gate.…` |
| `diff-cover` | `PASS` | 0 | 0.55 | `/home/romain/Documents/Projects/ORCIA-source-code-rag/.venv/bin/python -m diff_cover.diff_cover_tool /home/ro…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `36,473,821` / `12,282,861` |
| Weighted Cost / Pro Share | `9,185,432.90` units / `21.8%` |
| Cache Hit / Duplicate `read_file` Rate | `92.9%` / `3.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `05389a56-e507-4053-aeee-afaafc7dcb39, 28d20228-7989-4d68-9bb2-0803d304defe, 7c841571-1cf7-456b-9b93-3bcc4a24c5c2, a73abaa3-dc3a-499e-b5d8-1…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 92 | 22,378,078 | 93.0% | 111,904 | 4,091,172.50 | 44.5% |
| `gemini-4-hydrogen-tiered-high` | 42 | 4,267,046 | 92.4% | 57,007 | 947,175.90 | 10.3% |
| `gemini-4-hydrogen-tiered-xhigh` | 22 | 3,085,296 | 93.1% | 41,557 | 1,998,606.00 | 21.8% |
| `gemini-4-neon-high` | 62 | 6,743,401 | 92.9% | 81,787 | 2,148,478.50 | 23.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 22 | 5,491,590 |
| `other_tool` | 10 | 2,138,349 |
| `read_docs` | 4 | 139,713 |
| `read_src` | 73 | 8,650,707 |
| `read_test` | 28 | 4,049,406 |
| `run_test_or_check` | 23 | 6,036,346 |
| `shell_explore` | 37 | 5,393,619 |
| `write_src` | 12 | 2,376,982 |
| `write_test` | 9 | 2,197,109 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
- Added `apps/worker/src/orcia_worker/_git_repo_runtime.py` to satisfy the `<= 400 L` file ceiling while preserving all unit monkeypatch hooks on `orcia_worker.codegraph_indexer`.
- **Review Triage Log**:
- **arch-orcia (pro):** 1 Medium (`ds_tag` truncation on long-path `edge_key` breaking `other_sharing` pruning), 3 Low (`ON CONFLICT` missing `WHERE workspace_id = EXCLUDED.workspace_id` tenant guard, `resolve_worker_vault_cipher` outside `try/finally`, embedding `decrypted_key` not added to `secrets`). All 4 fixed via `bounded_rag_key(..., tail_tag=ds_tag)`, `WHERE <table>.workspace_id = EXCLUDED.workspace_id`, moving cipher resolution inside `try:`, and appending `decrypted_key` to `secrets`.
- **edge-case-hunter (flash):** 5 findings — `ds_tag` truncation on `edge_key`, `other_sharing` missing `COALESCE(NULLIF(BTRIM(ds.uri), ''), ec.base_url)` join on `enterprise_connectors`, sidecar `result=None` / `result.isError=True`, and empty-string `embedding_model_id` in `search_hybrid_rrf`. All fixed.
- **verification-gap (flash):** 2 test gaps + `ds_tag` truncation note — added PG18 commit `v3` `codegraph_enabled=False` persistence assertions and `test_shared_repo_uri_prunes_only_target_datasource_edges_postgres18` covering multi-datasource deep-path pruning.
- **Post-fixer gate:** `PASS [gate:post-fixer]: 6/6 checks`.
