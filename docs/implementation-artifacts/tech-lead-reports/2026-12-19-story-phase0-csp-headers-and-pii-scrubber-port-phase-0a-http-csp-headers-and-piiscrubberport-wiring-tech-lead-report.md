---
date: 2026-12-19
story: "story-phase0-csp-headers-and-pii-scrubber-port"
domain: "General (feature)"
summary: "Close `PREREQ-26.1`, `PREREQ-26.2`, and `PREREQ-26.3`: emit enforcing CSP and baseline security headers in `infra/docker/nginx.conf` and `apps/api/src/orcia_api/main.py`; define hexagonal `PiiScrubbe…"
status: done
route: dispatch
baseline_commit: "dc3f4aa0de14a81c2524859cf2963f4e49986291" # pragma: allowlist secret
review_loop_iteration: 1
---

# story-phase0-csp-headers-and-pii-scrubber-port — Phase 0a HTTP CSP Headers and PiiScrubberPort Wiring

- **Date**: 2026-12-19
- **Story / Sprint Key**: `story-phase0-csp-headers-and-pii-scrubber-port`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`
- **Author / Context**: Close `PREREQ-26.1`, `PREREQ-26.2`, and `PREREQ-26.3`: emit enforcing CSP and baseline security headers in `infra/docker/nginx.conf` and `apps/api/src/orcia_api/main.py`; define hexagonal `PiiScrubberPort` in `packages/orcia-core/src/orcia_core/ports/` wired at `apps/api/src/orcia_api/dependencies/assistant_tools.py`; and wire `PiiReversibleScrubber` into `_assistant_tool_sanitization.py` and `governed_tool_router.py` with `pii_redacted_count` recorded in `audit_ledger` metadata. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** REQ-01, REQ-02, REQ-03, INV-1, INV-3, INV-4, INV-5, OKR-1

**Problem:** ORCIA emits zero enforcing HTTP CSP/security headers, lacks a hexagonal `PiiScrubberPort` for `AD-19` isolation between `orcia_core.agents` and `orcia_core.gates`, and Step E tool sanitization omits reversible PII pseudonymization (`[PII_*]`) and `pii_redacted_count` audit tracking.

**Approach:** Add baseline enforcing security headers (no `navigate-to 'none'`) in `nginx.conf` and pure ASGI FastAPI middleware; define `PiiScrubberPort` in `orcia_core/ports/` wired at the Composition Root with a resilient sync Redis vault; and integrate secret-first + `PiiScrubberPort` scrubbing in Step E with `pii_redacted_count` persisted in `audit_ledger` metadata.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-19T07:33:14Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-ad26-assistant-plugins-webview/tickets/story-phase0-csp-headers-and-pii-scrubber-port.md`
- **Story ID**: `story-phase0-csp-headers-and-pii-scrubber-port`
- **Targets**: `8` | **Query tokens**: `and, csp, headers, http, phase, piiscrubberport, req, wiring`
- **Scope Ceiling**: `8/15` files
- **Risk Tier Hint**: `Tier-1 (branches>=80%, mutmut>=75%)`
- **Tier-1 Files**: `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py`, `packages/orcia-core/src/orcia_core/agents/_assistant_tool_sanitization.py`, `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py`

#### 1. Target Symbols & Line Ranges
- `apps/api/src/orcia_api/dependencies/assistant_tools.py` (`222` L, bounded-read required (>200 L)): 4 symbol(s)
- `apps/api/src/orcia_api/main.py` (`149` L, compact): 2 symbol(s)
- `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md` (`91` L, compact): *(no top-level exported symbols)*
- `infra/docker/nginx.conf` (`40` L, compact): *(no top-level exported symbols)*
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py` (`193` L, compact): 4 symbol(s)
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_sanitization.py` (`59` L, compact): 2 symbol(s)
- `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py` (`306` L, bounded-read required (>200 L)): 4 symbol(s)
- `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py` (`270` L, bounded-read required (>200 L)): 13 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/api/src/orcia_api/dependencies/assistant_tools.py:47-71` | `async def _resolve_user_workspace_permissions` |
| `apps/api/src/orcia_api/dependencies/assistant_tools.py:74-85` | `async def _is_rag_active_for_turn` |
| `apps/api/src/orcia_api/dependencies/assistant_tools.py:88-174` | `async def build_assistant_tool_catalog_context_async` |
| `apps/api/src/orcia_api/dependencies/assistant_tools.py:177-216` | `def get_governed_assistant_tool_router` |
| `apps/api/src/orcia_api/main.py:18-25` | `def _resolve_rehydrate_bearer_fn` |
| `apps/api/src/orcia_api/main.py:28-138` | `def create_app` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py:25-31` | `def _parse_optional_uuid` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py:34-90` | `async def record_tool_audit_ledger` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py:93-110` | `async def enqueue_arbitration_outbox_event` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py:113-185` | `def build_tool_sse_events` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_sanitization.py:26-32` | `def neutralize_untrusted_text` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_sanitization.py:35-56` | `def wrap_untrusted_tool_output` |
| `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py:61-303` | `class GovernedAssistantToolRouter` |
| `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py:97-101` | `GovernedAssistantToolRouter.build_authorized_catalog` |
| `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py:103-253` | `GovernedAssistantToolRouter.execute_tool_call` |
| `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py:255-303` | `GovernedAssistantToolRouter._finalize_denied` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:48-57` | `class PiiTokenVaultBackendPort` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:51-53` | `PiiTokenVaultBackendPort.setex` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:55-57` | `PiiTokenVaultBackendPort.get` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:61-67` | `class PiiScrubResult` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:70-225` | `class PiiReversibleScrubber` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:83-84` | `PiiReversibleScrubber._redis_key` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:86-97` | `PiiReversibleScrubber.get_token_map` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:99-106` | `PiiReversibleScrubber._save_token_map` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:108-176` | `PiiReversibleScrubber.scrub_text` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:178-201` | `PiiReversibleScrubber.scrub_payload` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:203-210` | `PiiReversibleScrubber.rehydrate_text` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:212-225` | `PiiReversibleScrubber.rehydrate_payload` |
| `packages/orcia-core/src/orcia_core/gates/pii_scrubber.py:228-262` | `def purge_executor_chain_of_thought` |

#### 1b. Transitive Blast Radius (1-hop)
- Source: `ast_fallback` (`645.5ms`) | Callers: `2` | Callees: `35` | Fallback: `endpoint_unset`
- **Tier-1 1-Hop Neighbors**: `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` (auth_iam), `apps/api/src/orcia_api/routers/auth.py` (auth_iam), `packages/orcia-core/src/orcia_core/agents/_assistant_tool_execution.py` (llm_safety), `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py` (llm_safety), `packages/orcia-core/src/orcia_core/agents/_assistant_tool_idempotency.py` (llm_safety), `packages/orcia-core/src/orcia_core/permissions/broker.py` (auth_iam)
##### Callers (`2`)
- `apps/api/src/orcia_api/__init__.py`
- `apps/api/src/orcia_api/dependencies/__init__.py`
##### Callees (`35`)
- `apps/api/src/orcia_api/_router_registry.py`
- `apps/api/src/orcia_api/dependencies/_assistant_tools_codegraph.py`
- `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py`
- `apps/api/src/orcia_api/dependencies/_core_providers.py`
- `apps/api/src/orcia_api/dependencies/_rag_availability_guards.py`
- `apps/api/src/orcia_api/dependencies/_telemetry_sinks.py`
- `apps/api/src/orcia_api/dependencies/_topology_sync.py`
- `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`
- `apps/api/src/orcia_api/dependencies/workspace_and_packs.py`
- `apps/api/src/orcia_api/errors/registry.py`
- `apps/api/src/orcia_api/middleware/trace_and_error.py`
- `apps/api/src/orcia_api/openapi_security.py`
- `apps/api/src/orcia_api/routers/_auth_pg_helpers.py` **[TIER-1: auth_iam]**
- `apps/api/src/orcia_api/routers/auth.py` **[TIER-1: auth_iam]**
- `packages/orcia-core/src/orcia_core/__init__.py`
- `packages/orcia-core/src/orcia_core/agents/__init__.py`
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_catalog.py`
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_execution.py` **[TIER-1: llm_safety]**
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py` **[TIER-1: llm_safety]**
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_idempotency.py` **[TIER-1: llm_safety]**
- *(+15 more)*

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` [canonical; parametrize: `test_requester_delegation_intersection_matrix`:L157, `test_workspace_acl_and_broker_denial_matrix`:L187, `test_human_approval_v5_and_anchor_gates_matrix`:L221] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._runtime_delegation)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L107, `test_can_manage_workspace_codegraph_matrix`:L224, `test_codegraph_read_span_anti_path_traversal`:L261, `test_codegraph_read_span_bounds_validation`:L278 (+3)] *(via reverse_import:orcia_api.dependencies._assistant_tools_codegraph, reverse_import:orcia_api.routers._assistant_llm_tools_and_budget)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_4_observer_and_rbac_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_blackboard_arbitration_routes.py, router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/gates.py, router_prefix:apps/api/src/orcia_api/routers/human_gates.py)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/security/test_secret_pii_telemetry_redaction_matrix.py` [canonical; parametrize: `test_secret_canary_redacted_across_logs_otel_outbox_and_sse`:L77, `test_pii_canary_redacted_across_logs_otel_outbox_and_sse_preserving_actor_email`:L148] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_audit)*
- `tests/security/test_ssrf_policy_matrix.py` [canonical; parametrize: `test_llm_ssrf_guard_blocks_dangerous_endpoints`:L89, `test_llm_ssrf_guard_allows_legitimate_endpoints`:L124, `test_remote_bench_ssrf_policy_matrix`:L154, `test_connector_base_url_ssrf_blocks_unsafe_targets`:L182 (+5)] *(via reverse_import:orcia_api.routers.assistant_llm_bridge, router_prefix:apps/api/src/orcia_api/routers/settings_and_studio.py)*
- `tests/security/test_story_22_2_security_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_25_1_personal_workspace_isolation.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_26_10_assistant_security_redteam.py` [legacy-story-file; parametrize: `test_redteam_empty_evidence_turn_engine_scrubs_fabricated_uris_and_empty_sha256`:L325, `test_redteam_draft_agent_cannot_be_invoked_or_exposed_bilingual`:L351] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_sanitization)*
- `tests/security/test_story_26_1_assistant_security_hardening.py` [legacy-story-file; parametrize: `test_cross_workspace_idor_rejected_for_uuid_and_slug`:L146] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_26_1_review_hardening.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.assistant_llm_prompts, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/security/test_api_security_baseline.py` [canonical; parametrize: `test_observer_persona_claire_is_rejected_on_mutation_endpoints`:L85, `test_ssrf_blocked_on_auth_settings_test_oidc_and_smtp_connector`:L208, `test_non_platform_admin_and_observer_cannot_read_or_mutate_auth_settings`:L248] *(via router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py, router_prefix:apps/api/src/orcia_api/routers/_blackboard_arbitration_routes.py)*
- `tests/security/test_authentication_enforcement.py` [canonical; parametrize: `test_persona_impersonation_is_only_allowed_in_local_and_test`:L54] *(via router_prefix:apps/api/src/orcia_api/routers/inbox_and_leases.py)*
- `tests/security/test_story_20_2_ontology_rbac_isolation.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/ontology_promotions.py)*
- `tests/security/test_story_22_1_security_guards.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- *(+5 more)*
##### Unit (`tests/unit/`)
- `tests/unit/test_rag_reindexer_vault_cipher_and_http_closure.py` [canonical] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.rag_reindexer)*
- `tests/unit/test_story_26_8_dbos_wiring_and_hydration.py` [legacy-story-file] *(via reverse_import:orcia_core.orchestration._internal, reverse_import:orcia_core.orchestration._internal._dbos_workflow_defs)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, router_prefix:apps/api/src/orcia_api/routers/_assistant_thread_messages_routes.py)*
- `tests/unit/tooling/test_finops_phase0_and_fmt_check.py` [canonical] *(via query-match)*
- `tests/unit/connectors/test_git_transport_and_codegraph_indexer.py` [canonical; parametrize: `test_shallow_clone_public_https_argv_env_and_sha`:L71] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.codegraph_indexer)*
- `tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py` [legacy-story-file] *(via reverse_import:orcia_connectors.bounded_workflow_v2, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/unit/core/test_reflexive_llm_stream_and_gate_adapters.py` [canonical] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents.errors)*
- `tests/unit/packs/test_soft_pack_activation_and_preflight.py` [canonical] *(via reverse_import:orcia_api.routers._workspace_packs_guards, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/unit/packs/test_story_31_1_security_and_starlark_dos.py` [legacy-story-file; parametrize: `test_apm_codec_rejects_unsafe_starlark_ast`:L69] *(via reverse_import:orcia_api.errors, reverse_import:orcia_api.errors._registry_classes)*
- `tests/unit/packs/test_story_31_3_ontology_and_autocomplete.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/unit/packs/test_story_31_4_slot_guard_and_errors.py` [legacy-story-file] *(via reverse_import:orcia_api.errors, reverse_import:orcia_api.errors.registry)*
- `tests/unit/packs/test_story_31_5_delete_rbac_and_legacy_export.py` [legacy-story-file] *(via reverse_import:orcia_api.routers._entity_delete_rbac)*
- `tests/unit/test_ai_model_delete_guards_and_mutations.py` [canonical] *(via reverse_import:orcia_core.orchestration._internal, reverse_import:orcia_core.orchestration._internal._sql_ai_model_delete_guards)*
- `tests/unit/test_assistant_llm_resolver_and_rag_guards.py` [canonical] *(via reverse_import:orcia_api.dependencies._rag_availability_guards, reverse_import:orcia_api.dependencies.orchestration_and_settings)*
- `tests/unit/test_assistant_locale_and_tool_loop_i18n.py` [canonical; parametrize: `test_outbox_locale_messages_all_events_fr_and_en`:L232] *(via reverse_import:orcia_api.routers._assistant_turn_producer, reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop)*
- `tests/unit/test_assistant_workspace_guards_and_sanitization.py` [canonical] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_sanitization)*
- `tests/unit/test_auth_oidc_and_pg_helpers.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/unit/test_core_worker_daemon_and_claim_check.py` [canonical] *(via reverse_import:orcia_api.dependencies.finops_and_triggers, reverse_import:orcia_worker)*
- `tests/unit/test_declarative_packs_and_durable_wizards_persistence.py` [canonical] *(via reverse_import:orcia_api.routers.packs)*
- `tests/unit/test_dramatiq_plumbing_and_indexing_worker.py` [canonical] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.codegraph_indexer)*
- *(+145 more)*
##### Contract & Evals
- `tests/evals/test_assistant_and_ontology_evals.py` [canonical; parametrize: `test_golden_assistant_and_ontology_case`:L73] *(via reverse_import:orcia_core.orchestration.assistant_agent, reverse_import:orcia_core.orchestration.seeds)*
- `tests/evals/test_assistant_tool_output_injection.py` [canonical; parametrize: `test_golden_tool_output_injection_neutralized`:L94] *(via reverse_import:orcia_core.agents)*
- `tests/evals/test_citations_golden_dataset.py` [canonical; parametrize: `test_golden_case_keeps_valid_and_strips_phantom_citations`:L72] *(via reverse_import:orcia_core.orchestration.assistant_turn_engine)*
- `tests/evals/test_live_model_evals_drift.py` [canonical] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_sanitization)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop, reverse_import:orcia_core.orchestration.assistant_process_launcher)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts, reverse_import:orcia_core.orchestration.assistant_governance)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/test_http_vertical_day0_and_agents_postgres18.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py, router_prefix:apps/api/src/orcia_api/routers/_pack_builder_help_routes.py)*
- `tests/integration/api/test_git_repo_indexing_pruning_and_rrf_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_worker, reverse_import:orcia_worker._git_repo_runtime)*
- `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.codegraph_indexer)*
- `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.rag_reindexer)*
- `tests/integration/api/test_workspace_datasource_uri_auth_and_rag_parity_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.dependencies._assistant_tools_helpers, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py` [canonical; shared-topology] *(via reverse_import:orcia_core.orchestration._internal, reverse_import:orcia_core.orchestration._internal.outbox_repository)*
- `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` [canonical; shared-topology] *(via reverse_import:tests.integration.resilience._helpers, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._assistant_turn_producer, reverse_import:orcia_core.orchestration.assistant_thread_messages)*
- `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_core.orchestration._internal, reverse_import:orcia_core.orchestration._internal._dbos_workflow_defs)*
- `tests/integration/test_epics_1_7_vertical_sql_wiring_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_core.orchestration._internal, reverse_import:orcia_core.orchestration._internal.sql_ai_model_mappings)*
- `tests/integration/test_story_10_2_redis_prompt_cache_and_outbox.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.orchestration.assistant_outbox_emitter, reverse_import:orcia_core.orchestration.assistant_three_speed_router)*
- `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:orcia_core.orchestration._internal, reverse_import:orcia_core.orchestration._internal.dbos_engine)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/integration/api/test_dbos_return_loops_and_claim_check.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/settings_and_studio.py)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/executions_trace.py)*
- `tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py` [legacy-story-file; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/settings_and_studio.py)*
- `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py, router_prefix:apps/api/src/orcia_api/routers/autonomous_supervision.py)*
- `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/integration/api/test_story_25_5_assistant_chat_only_and_rag_guard_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- *(+69 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` *(query-match)*
- `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` *(query-match)*
- `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` *(query-match)*
- `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` *(query-match)*
- `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` *(query-match)*
- `apps/web/e2e/10-command-palette-search.spec.ts` *(query-match)*
- `apps/web/e2e/12-epic16-reflexive-trace-and-line-inspector.spec.ts` *(query-match)*
- `apps/web/e2e/12-finops-and-audit-provenance.spec.ts` *(query-match)*
- `apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts` *(query-match)*
- `apps/web/e2e/14-auth-2fa-account-and-profile.spec.ts` *(query-match)*
- `apps/web/src/__tests__/day0-modal-and-settings-auth-token-wiring.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-16-4-reflexive-trace-wiring-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-23-5-sobriety-and-citations-wiring.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-074` | Real LLM wiring and multi-provider SSE streaming ('Send to My Assista… | feature | live | runtime | UJ-17 | 1 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 1 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-011` | Incremental differentiated indexing and tripartite Confluence↔Jira↔Gi… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-020` | Workflow-as-code YAML/JSON and multi-audience artifact templates | feature | live | runtime | UJ-1, UJ-10 | 1 |
| `CAP-023` | Mandatory human anchors and arbitration / tie-break | feature | live | runtime | UJ-5 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |
| `apps/web/src/__tests__/setup/dnaMechanismsMockHandlers.ts` | Vitest setup/mock helper module. | `handleDnaMechanismsMockRoute` |

**Always:** INV-1 (reuse existing `PiiReversibleScrubber`, `audit_ledger`, `GovernedAssistantToolRouter`), INV-3 (`lint-imports = 0`, zero `orcia_core.agents` -> `orcia_core.gates` imports, files `<= 400` L), INV-4 (PREREQ-26.1..3 closure), INV-5 (`diff-cover >= 80%`, Tier-1 branch coverage `>= 80%`, socket-hermetic `L1a`).

**Never:** Do not include `navigate-to` in CSP headers; never pass async `aioredis` client to sync `PiiTokenVaultBackendPort`; never store raw secrets in `pii:vault:run:<turn_id>`; never rehydrate `[PII_*]` tokens in tool payloads (`C2`/`C3`).

### 1.3 Acceptance Criteria
- REQ-01: WHEN FastAPI responds or `nginx.conf` is parsed, all 4 headers exist without `navigate-to`.
- REQ-02: WHEN `lint-imports` runs and DI builds the router, `0` DAG violations occur and `PiiReversibleScrubber` implements `PiiScrubberPort`.
- REQ-03: WHEN Step E sanitizes a tool payload with PII + secrets, secrets are masked before PII vaulting, PII becomes un-rehydrated `[PII_*]` tokens, and `audit_ledger` metadata records `pii_redacted_count`.

- **Ticket `verify`**: Unit/integration tests confirm baseline CSP and security headers, `lint-imports` passes with `0` violations, `PiiReversibleScrubber` pseudonymizes emails/IBANs/SSNs/phones on tool payloads (`[PII_*]`), and `pii_redacted_count` lands in `audit_ledger` metadata.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | Baseline HTTP headers | FastAPI `/api/v1/health`, `/ready`, error response, `nginx.conf` | All 4 headers present (`always` in nginx); zero `navigate-to` | Route override via `setdefault` preserved |
| REQ-02 | Hexagonal DI & DAG | `get_governed_assistant_tool_router(req)` + `lint-imports` | `PiiReversibleScrubber` injected; `lint-imports = 0` | Sync Redis failure falls back to in-memory vault |
| REQ-03 | Step E PII + secret scrub | Tool output with email, IBAN, SSN, phone, API secret | Secrets -> `[REDACTED_SECRET]` (not in vault); PII -> `[PII_*]`; `pii_redacted_count >= 4` in `audit_ledger` | `pii_scrubber=None` preserves legacy behavior |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `infra/docker/nginx.conf`, `apps/api/src/orcia_api/middleware/security_headers.py`, `middleware/__init__.py`, `main.py` — add baseline security headers (no `navigate-to`).
- [x] `packages/orcia-core/src/orcia_core/ports/pii_scrubber_port.py`, `ports/__init__.py`, `gates/pii_scrubber.py`, `apps/api/src/orcia_api/dependencies/assistant_tools.py` — define and wire `PiiScrubberPort`.
- [x] `observability/_internal/ecs_formatter.py`, `observability/logging.py`, `ports/assistant_tool_executor_port.py`, `agents/_assistant_tool_sanitization.py`, `agents/_assistant_tool_audit.py`, `agents/governed_tool_router.py` — Step E secret-first + PII scrub & audit metadata.
- [x] Extend `tests/unit/test_assistant_workspace_guards_and_sanitization.py`, create `tests/unit/test_ad26_phase0a_csp_and_pii_port.py`, extend `tests/integration/api/test_story_26_6b_tool_router_audit_outbox_postgres18.py`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | `Create` | `tests/unit/test_ad26_phase0a_csp_and_pii_port.py` | Socket-hermetic FastAPI header/override/SSE assertions, `nginx.conf` directive checks, `PiiScrubberPort` contract/re-exports, resilient sync Redis vault & `from_url` fallback, Step E `EXECUTED`/`DEDUPLICATED`/`DENIED` + `C2`/`C3` non-rehydration spy (`REQ-01..03`, `INV-1,3,5`). |
| L1b | `Extend` | `tests/unit/test_assistant_workspace_guards_and_sanitization.py` | Secret-first ordering, nested dict/list/`SecretRef`/scalar/secret-in-PII-key scrubbing, multi-token `[PII_*]` preservation, `run_id` whitespace fallback (`REQ-03`, `INV-3,5`). |
| L2 | `Extend` | `tests/integration/api/test_story_26_6b_tool_router_audit_outbox_postgres18.py` | Real PG18 `audit_ledger.metadata_jsonb` `pii_redacted_count >= 4` + real Redis 7.4 `pii:vault:run:<turn_id>` TTL & zero-secret check + Redis-backed `DEDUPLICATED` replay (`REQ-02, REQ-03`, `INV-1,5`). |
| L3 | `N/A` | — | No API contract / OpenAPI schema or frontend route/DTO changes (`web`, `connectors` untouched). |
| L4 | `N/A` | — | No LLM prompt, cassette, or model evaluation behavior changed (pure header + deterministic PII scrubber wiring). |
| Security | `Extend` | `tests/security/test_story_26_10_assistant_security_redteam.py` | Re-executed existing assistant red-team matrix verifying zero regression on secret/injection sanitization alongside `AD-19` AST check in `test_ad26_phase0a_csp_and_pii_port.py` (`INV-3,4`). |
| L5 | `N/A` | — | No Tier 2 Webview or UI rendering shipped in Phase 0a (Playwright header checks deferred to Story 4 per `AD-26`). |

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
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.68 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/mypy --strict apps/api apps/worker pac…` |
| `lint-tests` | `PASS` | 0 | 7.89 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.52 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_i18n_…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.37 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_integ…` |
| `lint-imports` | `PASS` | 0 | 0.35 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_spine.py --workspa…` |
| `rules-lint` | `PASS` | 0 | 0.08 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.33 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_test_fixture_i…` |
| `openapi-check` | `PASS` | 0 | 10.57 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/export_openapi.py --che…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_vitest_openapi…` |
| `coverage-gate` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/agent_check_lib/coverag…` |
| `diff-cover` | `PASS` | 0 | 0.27 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m diff_cover.diff_cover_tool c…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Cache Hit / Duplicate `read_file` Rate | — (ORCIA_TRANSCRIPTS_DIR unset) |
| `R-READ-02` Full Reads / Matched Convs | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
Pass 1 (`thorough`: `arch-orcia` pro, `edge-case-hunter` flash blind, `verification-gap` flash):
- **Fixed (High)**: Added `socket_connect_timeout=0.5`, `socket_timeout=0.5`, `retry_on_timeout=False` on sync Redis vault client; skipped `_save_token_map` when no new tokens are added (`pii_scrubber.py`).
- **Fixed (Medium)**: Added `close()` on `_ResilientSyncRedisPiiVault` + shutdown hook in `_lifespan_infra.py`; guarded `json.loads` with `(ValueError, TypeError)` and added TTL eviction on `_memory_vault` (`pii_scrubber.py`); relaxed `_PII_TOKEN_RE` to preserve delimiter-separated `[PII_*]` token-only lists (`ecs_formatter.py`); replaced `"default"` fallback with `uuid4().hex` (`_assistant_tool_sanitization.py`).
- **Fixed (Verification Gaps #1–6)**: Expanded L1a and L2 assertions for barrel re-exports, async-vs-sync Redis DI guard + `from_url` failure fallback, corrupt JSON + degraded memory vault, `C2`/`C3` non-rehydration spy, `DEDUPLICATED` output + L2 Redis TTL/replay, non-zero `_finalize_denied` `pii_redacted_count`, nested dict/list/`SecretRef`/scalar/secret-in-PII-key scrubbing, `run_id` whitespace fallback, non-HTTP ASGI pass-through, SSE headers, and nginx CSP directives.
- **Deferred/Accepted**: Keep exact Redis key `pii:vault:run:<turn_id>` per `REQ-03`; keep `default-src 'none'` on FastAPI baseline (`setdefault` allows `/docs` or `/plugin-assets/*` override); `test_story_26_6b_tool_router_audit_outbox_postgres18.py` was pre-existing >400L (`tests/**` warn-only); atomic Redis `HSETNX` and late Redis attach remain follow-ups.
