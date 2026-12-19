---
date: 2026-12-19
story: "story-phase0-tier2-rbac-tool-bridge-and-prompt-parity"
domain: "General (feature)"
summary: "Close `PREREQ-26.4`, `PREREQ-26.5`, and `PREREQ-26.6`: lock down Tier 2 UI asset import/activation in `_packs_scope_guards.py` and `_workspace_packs_guards.py` via `platform_settings` digest allowlis…"
status: done
route: dispatch
baseline_commit: "dae9d5bd690fba1bae414d2054821ae604d6f978" # pragma: allowlist secret
review_loop_iteration: 1
---

# story-phase0-tier2-rbac-tool-bridge-and-prompt-parity — Phase 0b Tier 2 RBAC Tool Bridge and Prompt Parity

- **Date**: 2026-12-19
- **Story / Sprint Key**: `story-phase0-tier2-rbac-tool-bridge-and-prompt-parity`
- **Capability(ies)**: `REQ-04`, `REQ-05`, `REQ-06`
- **Author / Context**: Close `PREREQ-26.4`, `PREREQ-26.5`, and `PREREQ-26.6`: lock down Tier 2 UI asset import/activation in `_packs_scope_guards.py` and `_workspace_packs_guards.py` via `platform_settings` digest allowlist (`If-Match`, `403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED`); add `POST /api/v1/workspaces/<ws_id>/assistant/turns/<turn_id>/plugin-tool-call` enforcing concrete workspace UUID (rejecting `scope-global`), `passthrough`, and `user ∩ plugin` delegation through `GovernedAssistantToolRouter` Steps A–E; and align 5-layer prompt definitions across `assistant_prompt_builder.py` and `assistant_prompt_preview.py` with sanitized `<plugin_formatting_capabilities>` slot and SHA-256 parity. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** REQ-04, REQ-05, REQ-06, INV-1, INV-3, INV-4, INV-5, OKR-1

**Problem:** Any non-admin writer can import/activate packs containing Tier 2 UI assets without digest approval, no governed HTTP endpoint bridges Tier 2 `callTool` requests through `GovernedAssistantToolRouter` (and `_assistant_tool_guards.py:135` skips ACL checks on `"scope-global"`), and 5-layer prompt definitions diverge between runtime assembly and Tab 3 governance preview.

**Approach:** Enforce a `PLATFORM_ADMIN`/`SECOPS` `platform_settings` digest allowlist (`If-Match` `428`/`412` + `SettingsChanged`) on Tier 2 pack imports and activations; expose `POST /api/v1/workspaces/{workspace_id}/assistant/turns/{turn_id}/plugin-tool-call` with strict JWT/cookie identity, concrete UUID enforcement, active `PUBLISHED` pack membership, `passthrough` lock, `user ∩ plugin` delegation ceiling, and Steps A–E routing (`origin="TIER2_WEBVIEW"`); and unify the 5-layer prompt IDs/immutability/SHA-256 hashing across runtime and preview with sanitized `<plugin_formatting_capabilities>` blocks.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-19T07:56:30Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-ad26-assistant-plugins-webview/tickets/story-phase0-tier2-rbac-tool-bridge-and-prompt-parity.md`
- **Story ID**: `story-phase0-tier2-rbac-tool-bridge-and-prompt-parity`
- **Targets**: `9` | **Query tokens**: `and, bridge, parity, phase, prompt, rbac, req, tier, tool`
- **Scope Ceiling**: `9/15` files
- **Risk Tier Hint**: `Tier-1 (branches>=80%, mutmut>=75%)`
- **Tier-1 Files**: `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py`, `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py`

#### 1. Target Symbols & Line Ranges
- `apps/api/src/orcia_api/routers/_packs_scope_guards.py` (`189` L, compact): 5 symbol(s)
- `apps/api/src/orcia_api/routers/_workspace_packs_guards.py` (`184` L, compact): 6 symbol(s)
- `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md` (`91` L, compact): *(no top-level exported symbols)*
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py` (`298` L, bounded-read required (>200 L)): 7 symbol(s)
- `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py` (`330` L, bounded-read required (>200 L)): 5 symbol(s)
- `packages/orcia-core/src/orcia_core/orchestration/_assistant_turn_engine_plan.py` (`173` L, compact): 3 symbol(s)
- `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py` (`287` L, bounded-read required (>200 L)): 6 symbol(s)
- `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py` (`261` L, bounded-read required (>200 L)): 9 symbol(s)
- `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py` (`219` L, bounded-read required (>200 L)): 14 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `apps/api/src/orcia_api/routers/_packs_scope_guards.py:26-61` | `async def filter_visible_pack_rows` |
| `apps/api/src/orcia_api/routers/_packs_scope_guards.py:64-103` | `async def resolve_and_authorize_import_scope` |
| `apps/api/src/orcia_api/routers/_packs_scope_guards.py:106-137` | `async def enforce_pack_bundle_delete_guard` |
| `apps/api/src/orcia_api/routers/_packs_scope_guards.py:140-155` | `async def authorize_agents_skills_scope` |
| `apps/api/src/orcia_api/routers/_packs_scope_guards.py:158-180` | `def filter_scoped_catalog_records` |
| `apps/api/src/orcia_api/routers/_workspace_packs_guards.py:40-42` | `def trace_id_for` |
| `apps/api/src/orcia_api/routers/_workspace_packs_guards.py:45-87` | `async def enforce_workspace_packs_access` |
| `apps/api/src/orcia_api/routers/_workspace_packs_guards.py:90-95` | `async def refresh_workspace_catalog_consistency` |
| `apps/api/src/orcia_api/routers/_workspace_packs_guards.py:98-119` | `def serialize_slot_binding` |
| `apps/api/src/orcia_api/routers/_workspace_packs_guards.py:122-146` | `def serialize_missing_datasource_slots` |
| `apps/api/src/orcia_api/routers/_workspace_packs_guards.py:149-174` | `def serialize_workspace_pack` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py:36-44` | `class ToolGuardVerdict` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py:47-55` | `def _coerce_optional_uuid` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py:58-66` | `def resolve_target_uri_from_request` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py:76-90` | `def _build_user_identity` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py:93-107` | `def _evaluate_delegated_permissions` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py:110-215` | `async def evaluate_permission_broker_step` |
| `packages/orcia-core/src/orcia_core/agents/_assistant_tool_guards.py:218-290` | `def evaluate_v5_and_human_anchor_step` |
| `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py:62-327` | `class GovernedAssistantToolRouter` |
| `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py:101-103` | `GovernedAssistantToolRouter.pii_scrubber` |
| `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py:105-109` | `GovernedAssistantToolRouter.build_authorized_catalog` |
| `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py:111-270` | `GovernedAssistantToolRouter.execute_tool_call` |
| `packages/orcia-core/src/orcia_core/agents/governed_tool_router.py:272-327` | `GovernedAssistantToolRouter._finalize_denied` |
| `packages/orcia-core/src/orcia_core/orchestration/_assistant_turn_engine_plan.py:32-58` | `def run_n1_intent_guard` |
| `packages/orcia-core/src/orcia_core/orchestration/_assistant_turn_engine_plan.py:62-72` | `class PreparedTurnPlan` |
| `packages/orcia-core/src/orcia_core/orchestration/_assistant_turn_engine_plan.py:75-173` | `async def assemble_prepared_turn_plan_async` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py:45-46` | `def _sha256_str` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py:49-287` | `class AssistantPromptBuilder` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py:52-190` | `AssistantPromptBuilder.assemble_prompt` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py:192-210` | `AssistantPromptBuilder.format_governance_and_folder_block` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py:212-261` | `AssistantPromptBuilder.build_system_instructions` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_builder.py:263-287` | `AssistantPromptBuilder.build_five_layers_preview` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py:32-34` | `def is_raw_uuid_string` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py:37-53` | `def resolve_human_workspace_label` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py:56-70` | `def resolve_human_user_label` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py:73-77` | `def resolve_human_speed_label` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py:80-84` | `def resolve_human_hat_label` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py:87-100` | `def resolve_default_hat` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py:103-120` | `def format_governance_and_folder_sections` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py:123-229` | `def build_five_layers_preview_items` |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_prompt_preview.py:232-261` | `def format_system_instructions_text` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:30-44` | `class SkillCatalogEntry` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:48-66` | `class McpExposedToolSpec` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:70-96` | `class AuthorizedToolDescriptor` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:87-96` | `AuthorizedToolDescriptor.to_llm_tool_schema` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:100-114` | `class AssistantToolCatalogContext` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:118-138` | `class AssistantToolExecutionRequest` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:142-146` | `class AssistantToolSseEvent` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:150-166` | `class AssistantToolExecutionResult` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:170-181` | `class ToolIdempotencyStorePort` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:173-175` | `ToolIdempotencyStorePort.get_cached_result` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:177-181` | `ToolIdempotencyStorePort.save_result` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:185-201` | `class AssistantToolExecutorPort` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:188-192` | `AssistantToolExecutorPort.build_authorized_catalog` |
| `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py:194-201` | `AssistantToolExecutorPort.execute_tool_call` |

#### 1b. Transitive Blast Radius (1-hop)
- Source: `ast_fallback` (`581.5ms`) | Callers: `16` | Callees: `41` | Fallback: `endpoint_unset`
- **Tier-1 1-Hop Neighbors**: `apps/api/src/orcia_api/routers/_assistant_llm_tools_and_budget.py` (llm_safety), `apps/api/src/orcia_api/routers/_finops_auth_guards.py` (auth_iam), `apps/api/src/orcia_api/routers/assistant_llm_prompts.py` (llm_safety), `apps/api/src/orcia_api/routers/auth.py` (auth_iam), `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py` (llm_safety), `packages/orcia-core/src/orcia_core/agents/_assistant_tool_execution.py` (llm_safety), `packages/orcia-core/src/orcia_core/agents/_assistant_tool_idempotency.py` (llm_safety), `packages/orcia-core/src/orcia_core/agents/_assistant_tool_sanitization.py` (llm_safety), `packages/orcia-core/src/orcia_core/permissions/broker.py` (auth_iam)
##### Callers (`16`)
- `apps/api/src/orcia_api/dependencies/_assistant_tools_codegraph.py`
- `apps/api/src/orcia_api/dependencies/_assistant_tools_helpers.py`
- `apps/api/src/orcia_api/dependencies/assistant_tools.py`
- `apps/api/src/orcia_api/dependencies/portal_and_assistant.py`
- `apps/api/src/orcia_api/routers/_assistant_llm_tools_and_budget.py` **[TIER-1: llm_safety]**
- `apps/api/src/orcia_api/routers/_assistant_tool_loop_rounds.py`
- `apps/api/src/orcia_api/routers/_assistant_turn_producer.py`
- `apps/api/src/orcia_api/routers/_assistant_turn_producer_tool_loop.py`
- `apps/api/src/orcia_api/routers/_entity_delete_rbac.py`
- `apps/api/src/orcia_api/routers/_pack_composer_helpers.py`
- `apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py`
- `apps/api/src/orcia_api/routers/_packs_export_legacy_route.py`
- `apps/api/src/orcia_api/routers/agents_and_skills.py`
- `apps/api/src/orcia_api/routers/assistant_background_turns.py`
- `apps/api/src/orcia_api/routers/assistant_llm_prompts.py` **[TIER-1: llm_safety]**
- `apps/api/src/orcia_api/routers/assistant_turns.py`
##### Callees (`41`)
- `apps/api/src/orcia_api/dependencies/__init__.py`
- `apps/api/src/orcia_api/dependencies/_core_providers.py`
- `apps/api/src/orcia_api/routers/_agents_and_skills_helpers.py`
- `apps/api/src/orcia_api/routers/_finops_auth_guards.py` **[TIER-1: auth_iam]**
- `apps/api/src/orcia_api/routers/_finops_scope_guards.py`
- `apps/api/src/orcia_api/routers/_pack_composer_helpers.py`
- `apps/api/src/orcia_api/routers/_packs_router_helpers.py`
- `apps/api/src/orcia_api/routers/auth.py` **[TIER-1: auth_iam]**
- `apps/api/src/orcia_api/schemas/_workspace_packs.py`
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_audit.py` **[TIER-1: llm_safety]**
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_catalog.py`
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_execution.py` **[TIER-1: llm_safety]**
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_idempotency.py` **[TIER-1: llm_safety]**
- `packages/orcia-core/src/orcia_core/agents/_assistant_tool_sanitization.py` **[TIER-1: llm_safety]**
- `packages/orcia-core/src/orcia_core/kernel/errors.py`
- `packages/orcia-core/src/orcia_core/kernel/events.py`
- `packages/orcia-core/src/orcia_core/kernel/ids.py`
- `packages/orcia-core/src/orcia_core/observability/logging.py`
- `packages/orcia-core/src/orcia_core/orchestration/_assistant_conversational_locales.py`
- `packages/orcia-core/src/orcia_core/orchestration/_assistant_conversational_prompt.py`
- *(+21 more)*

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_agent_authorization_and_tool_execution_matrix.py` [canonical; parametrize: `test_requester_delegation_intersection_matrix`:L157, `test_workspace_acl_and_broker_denial_matrix`:L187, `test_human_approval_v5_and_anchor_gates_matrix`:L221] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_idempotency)*
- `tests/security/test_story_7_4_observer_and_rbac_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L107, `test_can_manage_workspace_codegraph_matrix`:L224, `test_codegraph_read_span_anti_path_traversal`:L261, `test_codegraph_read_span_bounds_validation`:L278 (+3)] *(via reverse_import:orcia_api.dependencies._assistant_tools_codegraph, reverse_import:orcia_api.routers._assistant_llm_tools_and_budget)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via reverse_import:tests.unit.fakes, reverse_import:tests.unit.fakes.test_app_helpers)*
- `tests/security/test_story_25_4_ai_models_rbac_isolation.py` [legacy-story-file] *(via reverse_import:tests.unit.fakes, reverse_import:tests.unit.fakes.in_memory_reindex)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via reverse_import:tests.security._packs_red_team_fixtures, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/security/test_story_6_1_canary_leak_and_scope_guard.py` [legacy-story-file] *(via reverse_import:orcia_core.audit_finops, reverse_import:orcia_core.audit_finops.outbox_subscriber)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_org_units_rbac.py` [canonical; parametrize: `test_forbid_privilege_escalation_on_org_unit_invite_user`:L136, `test_non_delegated_roles_read_full_org_tree_readonly_and_mutations_403`:L207] *(via router_prefix:apps/api/src/orcia_api/routers/org_unit_invitations.py, router_prefix:apps/api/src/orcia_api/routers/org_units.py)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py, router_prefix:apps/api/src/orcia_api/routers/_git_connector_probe_routes.py)*
- `tests/security/test_story_20_1_delegation_and_audit_isolation.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/iam_accounts.py)*
- `tests/security/test_story_20_2_ontology_rbac_isolation.py` [legacy-story-file] *(via router_prefix:apps/api/src/orcia_api/routers/ontology_and_rag.py, router_prefix:apps/api/src/orcia_api/routers/ontology_promotions.py)*
- `tests/security/test_api_security_baseline.py` [canonical; parametrize: `test_observer_persona_claire_is_rejected_on_mutation_endpoints`:L85, `test_ssrf_blocked_on_auth_settings_test_oidc_and_smtp_connector`:L208, `test_non_platform_admin_and_observer_cannot_read_or_mutate_auth_settings`:L248] *(via reverse_import:tests.unit.fakes, reverse_import:tests.unit.fakes.test_app_helpers)*
- `tests/security/test_secret_pii_telemetry_redaction_matrix.py` [canonical; parametrize: `test_secret_canary_redacted_across_logs_otel_outbox_and_sse`:L77, `test_pii_canary_redacted_across_logs_otel_outbox_and_sse_preserving_actor_email`:L148] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_audit)*
- `tests/security/test_ssrf_policy_matrix.py` [canonical; parametrize: `test_llm_ssrf_guard_blocks_dangerous_endpoints`:L89, `test_llm_ssrf_guard_allows_legitimate_endpoints`:L124, `test_remote_bench_ssrf_policy_matrix`:L154, `test_connector_base_url_ssrf_blocks_unsafe_targets`:L182 (+5)] *(via reverse_import:orcia_api.routers.assistant_llm_bridge, reverse_import:orcia_api.routers.assistant_llm_providers)*
- `tests/security/test_story_22_1_security_guards.py` [legacy-story-file] *(via reverse_import:tests.unit.fakes, reverse_import:tests.unit.fakes.test_app_helpers)*
- `tests/security/test_story_22_2_security_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.middleware, reverse_import:orcia_api.middleware.trace_and_error)*
- `tests/security/test_story_22_3_security_guards.py` [legacy-story-file] *(via reverse_import:tests.unit.fakes, reverse_import:tests.unit.fakes.test_app_helpers)*
- *(+12 more)*
##### Unit (`tests/unit/`)
- `tests/unit/tooling/test_finops_phase0_and_fmt_check.py` [canonical] *(via query-match)*
- `tests/unit/connectors/test_story_18_3_codegraph_mcp_tools_and_providers.py` [legacy-story-file] *(via reverse_import:orcia_connectors.bounded_workflow_v2, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/unit/packs/test_story_31_5_delete_rbac_and_legacy_export.py` [legacy-story-file] *(via reverse_import:orcia_api.routers._entity_delete_rbac, reverse_import:tests.unit.fakes)*
- `tests/unit/test_ad26_phase0a_csp_and_pii_port.py` [canonical] *(via reverse_import:orcia_api.dependencies.assistant_tools, reverse_import:orcia_api.middleware)*
- `tests/unit/test_assistant_locale_and_tool_loop_i18n.py` [canonical; parametrize: `test_outbox_locale_messages_all_events_fr_and_en`:L232] *(via reverse_import:orcia_api.routers._assistant_turn_producer, reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop)*
- `tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py` [canonical] *(via reverse_import:orcia_core.bootstrap.seeder, reverse_import:orcia_core.orchestration.cognitive_router)*
- `tests/unit/test_prompt_assembly_cache_and_perf.py` [canonical] *(via reverse_import:orcia_api.routers._assistant_context_assembly, reverse_import:orcia_api.routers._assistant_ontology_cache)*
- `tests/unit/test_story_19_4_clean_day0_seeds_and_empty_tiers.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.assistant_llm_gemini_adapter, reverse_import:orcia_api.routers.assistant_llm_providers)*
- `tests/unit/test_story_26_2_core_llm_streaming_and_prompt_builder.py` [legacy-story-file] *(via reverse_import:orcia_core.orchestration.assistant_governance, reverse_import:orcia_core.orchestration.assistant_prompt_builder)*
- `tests/unit/test_story_26_2_prompt_builder_and_ast_guards.py` [legacy-story-file] *(via reverse_import:orcia_core.orchestration.llm_streaming_httpx, reverse_import:orcia_core.ports)*
- `tests/unit/test_story_26_6a_tool_dialects_and_budgets.py` [legacy-story-file] *(via reverse_import:orcia_core.orchestration.assistant_loop_budgets, reverse_import:orcia_core.orchestration.llm_streaming_httpx)*
- `tests/unit/test_story_26_6b_governed_tool_router_and_catalog.py` [legacy-story-file] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_profile_guard)*
- `tests/unit/test_story_27_7_bilingual_backend_errors_and_prompts.py` [legacy-story-file] *(via reverse_import:orcia_api.errors, reverse_import:orcia_api.errors.registry)*
- `tests/unit/test_story_4_1_sandbox_tier1_and_pattern_drift.py` [legacy-story-file] *(via reverse_import:orcia_core.orchestration.step_executors, router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py)*
- `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` [canonical] *(via reverse_import:tests.unit.fakes, reverse_import:tests.unit.fakes.test_app_helpers)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/unit/tooling/test_agent_check_output_and_impact.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py, router_prefix:apps/api/src/orcia_api/routers/_git_connector_probe_routes.py)*
- `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/unit/tooling/test_golden_defects_parity.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py, router_prefix:apps/api/src/orcia_api/routers/health.py)*
- *(+197 more)*
##### Contract & Evals
- `tests/evals/test_assistant_and_ontology_evals.py` [canonical; parametrize: `test_golden_assistant_and_ontology_case`:L73] *(via reverse_import:orcia_core.orchestration.assistant_agent, reverse_import:orcia_core.orchestration.assistant_harness)*
- `tests/evals/test_assistant_tool_output_injection.py` [canonical; parametrize: `test_golden_tool_output_injection_neutralized`:L94] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.orchestration.assistant_harness)*
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts, reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard)*
- `tests/evals/test_citations_golden_dataset.py` [canonical; parametrize: `test_golden_case_keeps_valid_and_strips_phantom_citations`:L72] *(via reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard, reverse_import:orcia_core.orchestration.assistant_turn_engine)*
- `tests/evals/test_live_model_evals_drift.py` [canonical] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.agents._assistant_tool_sanitization)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via reverse_import:orcia_api.routers._assistant_turn_producer_tool_loop, reverse_import:orcia_core.orchestration.assistant_citations_and_v5_guard)*
- `tests/evals/test_story_26_5_ontology_relevance_evals.py` [legacy-story-file; parametrize: `test_golden_ontology_relevance_axioms_and_hat_translation_in_layer_2`:L113] *(via reverse_import:orcia_core.ontology.context_ranker, reverse_import:orcia_core.orchestration.assistant_prompt_builder)*
- `tests/evals/test_story_6_2_cognitive_escalation_finops.py` [legacy-story-file] *(via reverse_import:orcia_core.audit_finops, reverse_import:orcia_core.audit_finops.finops_models)*
- `tests/evals/test_story_6_3_cognitive_governance_evals.py` [legacy-story-file; parametrize: `test_eval_rubber_stamping_fatigue_golden_dataset`:L52, `test_eval_architecture_drift_waiver_differentiation`:L105] *(via reverse_import:orcia_core.audit_finops, reverse_import:orcia_core.audit_finops.cognitive_impact_service)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_workspace_datasource_uri_auth_and_rag_parity_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.dependencies._assistant_tools_helpers, reverse_import:orcia_api.routers._assistant_context_assembly)*
- `tests/integration/test_story_10_2_redis_prompt_cache_and_outbox.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.orchestration.assistant_outbox_emitter, reverse_import:orcia_core.orchestration.assistant_three_speed_router)*
- `tests/integration/test_story_31_5_rbac_and_roundtrip_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_catalog_delete_routes.py, router_prefix:apps/api/src/orcia_api/routers/_pack_composer_publish_routes.py)*
- `tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py` [canonical; standalone-container] *(via reverse_import:tests.integration.api._assistant_turn_engine_pg18_helpers, reverse_import:tests.integration.api._pg18_story_26_5_helpers)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via reverse_import:tests.integration.api._assistant_turn_engine_pg18_helpers, reverse_import:tests.integration.api._pg18_story_26_5_helpers)*
- `tests/integration/api/test_codegraph_assistant_tools_postgres18.py` [canonical; standalone-container] *(via reverse_import:orcia_api.dependencies.assistant_tools, reverse_import:orcia_api.routers._assistant_llm_tools_and_budget)*
- `tests/integration/api/test_git_repo_indexing_pruning_and_rrf_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_core.rag, reverse_import:orcia_core.rag._git_ast_indexer)*
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, router_prefix:apps/api/src/orcia_api/routers/_git_connector_probe_routes.py)*
- `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_worker, reverse_import:orcia_worker.codegraph_indexer)*
- `tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.bootstrap._internal.sql_workspace_datasources_mutations, reverse_import:orcia_core.rag)*
- `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_core.rag, reverse_import:orcia_core.rag._internal)*
- `tests/integration/api/test_story_20_1_org_delegation_and_audit_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, router_prefix:apps/api/src/orcia_api/routers/auth.py)*
- `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:tests.integration.api._pg18_story_26_5_helpers, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/integration/api/test_story_26_6a_supports_tools_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:tests.integration.api._pg18_story_26_5_helpers, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/integration/api/test_story_26_6b_tool_router_audit_outbox_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:orcia_core.agents, reverse_import:orcia_core.orchestration._internal)*
- `tests/integration/resilience/test_concurrent_claim_and_locks_postgres18_redis.py` [canonical; shared-topology] *(via reverse_import:orcia_core.audit_finops, reverse_import:orcia_core.orchestration._internal)*
- `tests/integration/resilience/test_sse_disconnect_and_reconnect_postgres18_redis.py` [canonical; shared-topology] *(via reverse_import:tests.integration.resilience._helpers, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/resilience/test_transient_infra_degradation_and_llm_timeout_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._assistant_turn_producer, reverse_import:orcia_core.agents._internal.redis_event_stream)*
- `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_core.audit_finops, reverse_import:orcia_core.orchestration._internal)*
- `tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py` [legacy-story-file; standalone-container] *(via reverse_import:orcia_core.orchestration._internal, reverse_import:orcia_core.orchestration._internal.dbos_engine)*
- *(+86 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/22-assistant-tool-loop-approval-and-reattach.spec.ts` *(query-match)*
- `apps/web/src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts` *(query-match)*
- `apps/web/src/__tests__/story-17-1-settings-5-tabs-and-rbac.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-29-3-assistant-sanitization-and-rbac-notices.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-33-2b-admin-rbac-and-mcp-bench.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/assistant-workspace-citations-and-tools.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-052` | Multi-provider LLM abstraction and automatic tier-based routing | feature | live | runtime | UJ-15 | 1 |
| `CAP-092` | 'My Agents' menu — pack visibility and bridge to assistant | feature | live | runtime | UJ-19 | 1 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 1 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-011` | Incremental differentiated indexing and tripartite Confluence↔Jira↔Gi… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-020` | Workflow-as-code YAML/JSON and multi-audience artifact templates | feature | live | runtime | UJ-1, UJ-10 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `tests/unit/fakes/sandbox_tdd_fake.py` | Test-only child shim for `tier2_runner.py` stubbing only `pytest`/`ruff` `subprocess.run`. | `write_tier2_subprocess_shim()` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |

**Always:** INV-1 (reuse existing `platform_settings`, `declarative_pack_bundles`, `workspace_pack_activations`, `GovernedAssistantToolRouter`, `audit_ledger`, `domain_events_outbox`), INV-3 (`lint-imports = 0`, files `<= 400` L), INV-4 (`PREREQ-26.4..26.6` closure), INV-5 (`diff-cover >= 80%`, Tier-1 branch coverage `>= 80%`, OpenAPI 0-diff).

**Never:** Never pass `contributes.promptCapabilities` via `system_instructions_override`; never allow non-admin Tier 2 import/activation or unapproved digests; never bypass Step B (`CONTINUE_IN_PROCESS` + `HumanArbitrationRequested`); never use `persona_key` fallback on `plugin-tool-call`.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Negative RBAC tests prove `403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED` and `If-Match` enforcement; endpoint tests verify concrete UUID rejection of `scope-global`, `passthrough`, and `audit_ledger` logging; prompt tests verify identical layer IDs, immutability flags, and SHA-256 parity.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-04 | Tier 2 RBAC & allowlist | Non-admin import/activation or unapproved digest; allowlist mutation | `403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED`; allowlist update requires approver + `If-Match` | `428`/`412` on missing/stale `If-Match`; `403` on non-approver |
| REQ-05 | `plugin-tool-call` bridge | `"scope-global"`, undeclared tool, observer, valid read tool, SI write | Invalid scope `400`; undeclared/observer `403`; valid runs Steps A–E with `origin="TIER2_WEBVIEW"` | Step B returns `APPROVAL_REQUIRED` + `CONTINUE_IN_PROCESS` |
| REQ-06 | 5-layer prompt parity | Identical workspace/user/pack/plugin inputs; `[LAYER_1]` injection | Identical layer IDs, immutability, SHA-256 across runtime and preview; markers escaped | `<= 800` chars/plugin, `<= 2,400` chars total |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- _None._

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | `Create` | `tests/unit/test_ad26_phase0b_rbac_tool_bridge_and_prompt_parity.py` | Negative/positive RBAC, digest allowlist `If-Match`/`SettingsChanged`/`execute_approved_digests`, fail-closed zip/manifest checks, `plugin-tool-call` UUID/observer/revocation/mismatch/delegation/idempotency matrix, and FR/EN 5-layer SHA-256 parity + injection escaping (`REQ-04..06`, `INV-1,3,5`). |
| L1b | `Extend` | `tests/unit/test_story_3_3_assistant_agent_5_nodes_and_context_ports.py` | Updated Layer 1 ID assertion to `1_CONSTITUTION` and added `assert service._engine is not None` for strict mypy. |
| L2 | `Create` | `tests/integration/api/test_ad26_phase0b_plugin_tool_bridge_postgres18.py` | Real PG18 + Redis: unapproved activation/call `403`, `PATCH /api/v1/settings/entries` with `If-Match`, `scope-global` `400`, undeclared tool / unknown plugin `403`, valid read call + PII non-leak + `ASSISTANT_TOOL_INVOKED`/`DENIED` metadata, Step B `HumanArbitrationRequested` outbox (`REQ-04, REQ-05`, `INV-1,5`). |
| L3 | `Extend` | `tests/contract/test_openapi_contract.py` | OpenAPI 3.1 0-diff check after regenerating `packages/api-client/` (`AD-1`, `AD-17`). |
| L4 | `N/A` | — | Deterministic prompt assembly parity only; no LLM cassette/model behavior changed. |
| Security | `N/A` | — | No new security suite file required; reused existing `tests/security/test_story_31_7_packs_isolation_and_guards.py` and `tests/security/test_agent_authorization_and_tool_execution_matrix.py` (all PASS). |
| L5 | `N/A` | — | No UI/Webview component shipped in Phase 0b (deferred to Stories 3–4). |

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
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.81 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/mypy --strict apps/api apps/worker pac…` |
| `lint-tests` | `PASS` | 0 | 8.22 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.49 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_i18n_…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.66 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_integ…` |
| `lint-imports` | `PASS` | 0 | 0.39 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_spine.py --workspa…` |
| `rules-lint` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.67 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_test_fixture_i…` |
| `openapi-check` | `PASS` | 0 | 10.76 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/export_openapi.py --che…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_vitest_openapi…` |
| `coverage-gate` | `PASS` | 0 | 0.32 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/agent_check_lib/coverag…` |
| `diff-cover` | `PASS` | 0 | 0.50 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m diff_cover.diff_cover_tool c…` |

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
Pass 1 (`thorough`: `arch-orcia` pro, blind `edge-case-hunter` flash, `verification-gap` flash):
- **Fixed (High — Server-side execute approval)**: Removed trust in manifest `secops_execute_approved`; added server-side `execute_approved_digests` in `platform_settings` (`_tier2_allowlist.py`, `platform_settings.py`, `assistant_plugin_tools.py`).
- **Fixed (High — Fail-closed ZIP/manifest guards)**: Aligned `_tier2_plugin_guards.py` max entry size to `MAX_SINGLE_FILE_BYTES` (2 MiB) with bounded `zf.open().read(MAX+1)`; fail closed (`PackInvalidArchiveError`) on oversized/malformed manifests and non-list `assistant_plugins`; aligned `_collect_plugin_entries` root keys; eliminated partial-allowlist bypass via per-entry digest fallback/sentinel; verified declared `asset_path` bytes against claimed SHA-256; enforced `GLOBAL`/`BU` scope check even when `scope_type` is `None`; fail closed in `_workspace_packs_guards.py` when `bundle_row is None` with active engine.
- **Fixed (High — Audit collision, revocation & lookup)**: Namespaced `uuid5` `source_event_id` by `origin`/`workspace_id`/`user_id`/`plugin_id` (`_assistant_tool_audit.py`); enforced `approved_digests` check on all `plugin-tool-call` calls (blocking revoked digests for read tools too); fixed `("read",)` tuple fallback bug and added `dpb.scope_type IN ('GLOBAL', 'BU')` + deterministic `ORDER BY` (`_sql_pack_plugin_lookup.py`).
- **Fixed (Medium)**: Validated non-blank `turn_id`, rejected mismatched `payload.asset_sha256`, logged `asset_sha256=None` when `plugin_spec is None`, sanitized `:` in `plugin_id` inside idempotency key; appended plugin capabilities strictly *after* `ontology_block` in `build_system_instructions`; sanitized `plugin_id` marker tags (`[LAYER_1]`), guarded non-string `snippet`, capped raw text before escaping (`_plugin_prompt_capabilities.py`), and sanitized ontology text in `assistant_prompt_preview.py`.
- **Fixed (Verification Gaps)**: Expanded L1a and L2 assertions for positive BU Tier 2 import, `SECOPS` approver, `WORKSPACE`-scoped activation rejection, partial-allowlist/malformed-zip/mismatch/none-scope checks, revoked digest read denial, `execute_approved_digests` vs manifest flag, `ScopeAccessGuard` 404, HTTP `400` on `"scope-global"`/`"global"`/`"not-a-uuid"`, idempotency replay + cross-plugin audit uniqueness, `locale="fr"` parity, fallback `assemble_prompt` branch, cross-layer 2,400-char cap, `ontology_concepts_summary` ordering, and PG18 `PATCH /api/v1/settings/entries` with `If-Match` + PII absence assertion.
- **Deferred/Accepted**: PG18 persistence/sync for `PlatformSettingsService` (pre-existing in-memory service across the repo) and SeaweedFS CAS per-asset serving (`/plugin-assets/<asset_sha256>`) remain scoped to Story 5 (`AD-26` Phase 3); `allow_system_override=True` remains internal-only (`False` by default, zero untrusted callers).
