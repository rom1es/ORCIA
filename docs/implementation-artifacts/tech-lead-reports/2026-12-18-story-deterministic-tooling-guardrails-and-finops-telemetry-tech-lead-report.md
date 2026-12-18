---
date: 2026-12-18
story: "story-deterministic-tooling-guardrails-and-finops-telemetry"
domain: "General (feature)"
summary: "Deterministic Tooling Guardrails and FinOps Telemetry"
status: built
route: dispatch
baseline_commit: "676258340939f20b7bfc59dc498baa04d393709c" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-deterministic-tooling-guardrails-and-finops-telemetry — Deterministic Tooling Guardrails and FinOps Telemetry

- **Date**: 2026-12-18
- **Story / Sprint Key**: `story-deterministic-tooling-guardrails-and-finops-telemetry`
- **Capability(ies)**: `none`
- **Author / Context**: Deterministic Tooling Guardrails and FinOps Telemetry | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
_No intent section recorded._

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-18T07:29:36Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-finops-hardening-wave-3/tickets/story-deterministic-tooling-guardrails-and-finops-telemetry.md`
- **Story ID**: `story-deterministic-tooling-guardrails-and-finops-telemetry`
- **Targets**: `15` | **Query tokens**: `and, deterministic, finops, guardrails, req, telemetry, tooling`
- **Scope Ceiling**: `15/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `scripts/agent_check.py` (`351` L, bounded-read required (>200 L)): 4 symbol(s)
- `scripts/agent_check_lib/finops_helpers.py` (`297` L, bounded-read required (>200 L)): 7 symbol(s)
- `scripts/agent_check_lib/impact.py` (`379` L, bounded-read required (>200 L)): 12 symbol(s)
- `scripts/agent_check_lib/scout_story.py` (`259` L, bounded-read required (>200 L)): 12 symbol(s)
- `scripts/agent_check_lib/stage_diff.py` (`211` L, bounded-read required (>200 L)): 7 symbol(s)
- `scripts/agent_check_lib/token_parser.py` (`298` L, bounded-read required (>200 L)): 9 symbol(s)
- `scripts/agent_token_report.py` (`386` L, bounded-read required (>200 L)): 7 symbol(s)
- `scripts/preflight_story_scope.py` (`307` L, bounded-read required (>200 L)): 7 symbol(s)
- `tests/unit/connectors/test_connector_protocol_and_write_preview.py` (`132` L, compact): 4 symbol(s)
- `tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py` (`301` L, bounded-read required (>200 L)): 4 symbol(s)
- `tests/unit/tooling/test_agent_check_output_and_impact.py` (`268` L, bounded-read required (>200 L)): 6 symbol(s)
- `tests/unit/tooling/test_agent_token_report.py` (`501` L, bounded-read required (>200 L)): 12 symbol(s)
- `tests/unit/tooling/test_finops_phase0_and_fmt_check.py` (`108` L, compact): 3 symbol(s)
- `tests/unit/tooling/test_preflight_and_governance_lint.py` (`388` L, bounded-read required (>200 L)): 10 symbol(s)
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` (`398` L, bounded-read required (>200 L)): 12 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `scripts/agent_check.py:37-152` | `def _build_parser` |
| `scripts/agent_check.py:155-162` | `def _load_worker_finish` |
| `scripts/agent_check.py:165-229` | `def _dispatch_subcommand` |
| `scripts/agent_check.py:232-347` | `def main` |
| `scripts/agent_check_lib/finops_helpers.py:29-30` | `def _default_cmd_runner` |
| `scripts/agent_check_lib/finops_helpers.py:33-66` | `def _resolve_ticket_info` |
| `scripts/agent_check_lib/finops_helpers.py:69-157` | `def run_phase0` |
| `scripts/agent_check_lib/finops_helpers.py:160-184` | `def phase0_main` |
| `scripts/agent_check_lib/finops_helpers.py:187-195` | `def _classify_line_limit` |
| `scripts/agent_check_lib/finops_helpers.py:198-258` | `def run_fmt_check` |
| `scripts/agent_check_lib/finops_helpers.py:261-297` | `def fmt_check_main` |
| `scripts/agent_check_lib/impact.py:57-63` | `class ImpactPlan` |
| `scripts/agent_check_lib/impact.py:66-84` | `def _module_name_for_path` |
| `scripts/agent_check_lib/impact.py:87-102` | `def _extract_imported_modules` |
| `scripts/agent_check_lib/impact.py:105-136` | `def _build_reverse_import_graph` |
| `scripts/agent_check_lib/impact.py:139-154` | `def _extract_static_path_chunks` |
| `scripts/agent_check_lib/impact.py:157-221` | `def _collect_router_paths` |
| `scripts/agent_check_lib/impact.py:224-229` | `def _is_unit_or_fast_test_rel` |
| `scripts/agent_check_lib/impact.py:232-237` | `def _is_integration_test_rel` |
| `scripts/agent_check_lib/impact.py:240-244` | `def _defines_api_router` |
| `scripts/agent_check_lib/impact.py:247-252` | `def _is_public_router_rel` |
| `scripts/agent_check_lib/impact.py:255-256` | `def _is_router_rel` |
| `scripts/agent_check_lib/impact.py:259-379` | `def select_impacted_targets` |
| `scripts/agent_check_lib/scout_story.py:28-34` | `class SymbolSlice` |
| `scripts/agent_check_lib/scout_story.py:37-70` | `def extract_py_symbol_slices` |
| `scripts/agent_check_lib/scout_story.py:73-97` | `def _find_ts_symbol_end` |
| `scripts/agent_check_lib/scout_story.py:100-118` | `def extract_ts_symbol_slices` |
| `scripts/agent_check_lib/scout_story.py:121-131` | `def format_symbol_manifest_table` |
| `scripts/agent_check_lib/scout_story.py:134-135` | `class ScoutStoryError` |
| `scripts/agent_check_lib/scout_story.py:139-145` | `class StoryScoutInputs` |
| `scripts/agent_check_lib/scout_story.py:148-150` | `def _sanitize_story_id` |
| `scripts/agent_check_lib/scout_story.py:153-158` | `def _as_str_list` |
| `scripts/agent_check_lib/scout_story.py:161-174` | `def _extract_path_like` |
| `scripts/agent_check_lib/scout_story.py:177-189` | `def _extract_target_sections` |
| `scripts/agent_check_lib/scout_story.py:192-259` | `def resolve_story_scout_inputs` |
| `scripts/agent_check_lib/stage_diff.py:24-31` | `class StageDiffResult` |
| `scripts/agent_check_lib/stage_diff.py:34-41` | `def _run_git` |
| `scripts/agent_check_lib/stage_diff.py:44-53` | `def _resolve_base_commit` |
| `scripts/agent_check_lib/stage_diff.py:56-74` | `def build_exclude_pathspecs` |
| `scripts/agent_check_lib/stage_diff.py:77-89` | `def _diff_untracked_file` |
| `scripts/agent_check_lib/stage_diff.py:92-159` | `def stage_filtered_diff` |
| `scripts/agent_check_lib/stage_diff.py:162-211` | `def main` |
| `scripts/agent_check_lib/token_parser.py:78-107` | `class ConversationStats` |
| `scripts/agent_check_lib/token_parser.py:110-126` | `def extract_tokens` |
| `scripts/agent_check_lib/token_parser.py:129-142` | `def _parse_calls_field` |
| `scripts/agent_check_lib/token_parser.py:145-163` | `def extract_tool_calls` |
| `scripts/agent_check_lib/token_parser.py:166-170` | `def _read_path_and_range` |
| `scripts/agent_check_lib/token_parser.py:173-187` | `def _is_dup_read` |
| `scripts/agent_check_lib/token_parser.py:190-204` | `def _classify_call` |
| `scripts/agent_check_lib/token_parser.py:207-210` | `def _is_llm_turn_record` |
| `scripts/agent_check_lib/token_parser.py:213-298` | `def analyze_transcript` |
| `scripts/agent_token_report.py:55-69` | `class CostModelConfig` |
| `scripts/agent_token_report.py:72-75` | `def _coerce_patterns` |
| `scripts/agent_token_report.py:78-99` | `def load_cost_config` |
| `scripts/agent_token_report.py:102-114` | `def classify_model_tier` |
| `scripts/agent_token_report.py:117-233` | `def aggregate_reports` |
| `scripts/agent_token_report.py:236-325` | `def format_markdown` |
| `scripts/agent_token_report.py:328-382` | `def main` |
| `scripts/preflight_story_scope.py:58-77` | `def expand_braces` |
| `scripts/preflight_story_scope.py:80-97` | `def _normalize_candidate` |
| `scripts/preflight_story_scope.py:100-120` | `def extract_story_paths` |
| `scripts/preflight_story_scope.py:123-143` | `def load_impact_json` |
| `scripts/preflight_story_scope.py:150-168` | `def _verdict` |
| `scripts/preflight_story_scope.py:171-265` | `def evaluate_story_scope` |
| `scripts/preflight_story_scope.py:268-303` | `def main` |
| `tests/unit/connectors/test_connector_protocol_and_write_preview.py:24-45` | `async def test_all_enterprise_connectors_implement_orcia_connector_protocol` |
| `tests/unit/connectors/test_connector_protocol_and_write_preview.py:49-83` | `async def test_execute_write_rejects_missing_or_tampered_signed_approval_token` |
| `tests/unit/connectors/test_connector_protocol_and_write_preview.py:87-114` | `async def test_confluence_git_mcp_and_sql_readonly_write_preview_enforcement` |
| `tests/unit/connectors/test_connector_protocol_and_write_preview.py:118-132` | `async def test_codegraph_mcp_connector_strictly_readonly` |
| `tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py:41-48` | `def _mock_tdd_subprocess` |
| `tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py:51-137` | `def test_story_4_1a_container_spec_and_bimodal_tdd_red_green` |
| `tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py:140-222` | `def test_story_4_1a_tier2_isolation_network_fs_memory_and_timeout` |
| `tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py:225-301` | `def test_story_4_1a_five_deployment_roles_and_docling_isolation_and_api` |
| `tests/unit/tooling/test_agent_check_output_and_impact.py:19-22` | `def test_pass_and_skip_single_line_formatting` |
| `tests/unit/tooling/test_agent_check_output_and_impact.py:25-63` | `def test_parse_pytest_junitxml_lists_all_ids_and_caps_tracebacks_at_three` |
| `tests/unit/tooling/test_agent_check_output_and_impact.py:66-92` | `def test_parse_vitest_json_lists_all_failures_and_caps_tracebacks` |
| `tests/unit/tooling/test_agent_check_output_and_impact.py:95-164` | `def test_impact_selection_import_graph_router_prefix_and_vitest` |
| `tests/unit/tooling/test_agent_check_output_and_impact.py:167-213` | `def test_collect_router_paths_omits_generic_roots_and_combines_routes` |
| `tests/unit/tooling/test_agent_check_output_and_impact.py:216-268` | `def test_collect_router_paths_extracts_param_subresources_without_broad_parent` |
| `tests/unit/tooling/test_agent_token_report.py:16-18` | `def _write_jsonl` |
| `tests/unit/tooling/test_agent_token_report.py:21-37` | `def _planner` |
| `tests/unit/tooling/test_agent_token_report.py:40-53` | `def test_token_report_graceful_skip_when_env_unset_or_missing_dir` |
| `tests/unit/tooling/test_agent_token_report.py:56-98` | `def test_token_report_handles_edge_records_and_secondary_activities` |
| `tests/unit/tooling/test_agent_token_report.py:101-230` | `def test_token_report_parses_epic31_schema_activities_dupes_and_generated_reads` |
| `tests/unit/tooling/test_agent_token_report.py:233-273` | `def test_token_report_antigravity_planner_response_cache_read_and_multi_conv` |
| `tests/unit/tooling/test_agent_token_report.py:293-299` | `def test_token_parser_classifies_agent_check_subcommands_and_governance_scripts` |
| `tests/unit/tooling/test_agent_token_report.py:322-333` | `def test_token_parser_counts_r_read_02_full_reads` |
| `tests/unit/tooling/test_agent_token_report.py:337-361` | `def test_token_report_story_scan_checks_50_lines_and_normalizes_separators` |
| `tests/unit/tooling/test_agent_token_report.py:364-414` | `def test_token_report_weighted_cost_model_across_tiers_and_markdown` |
| `tests/unit/tooling/test_agent_token_report.py:417-451` | `def test_token_report_custom_cost_config_override` |
| `tests/unit/tooling/test_agent_token_report.py:454-501` | `def test_token_report_fails_closed_without_conv_and_supports_env_plan_and_window` |
| `tests/unit/tooling/test_finops_phase0_and_fmt_check.py:14-36` | `def _seed_phase0_repo` |
| `tests/unit/tooling/test_finops_phase0_and_fmt_check.py:39-61` | `def test_agent_check_phase0_runs_synchronously_and_writes_scout_pack` |
| `tests/unit/tooling/test_finops_phase0_and_fmt_check.py:64-108` | `def test_agent_check_fmt_check_runs_ruff_mypy_and_enforces_400l_only_on_prod` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:20-24` | `def _make_files` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:27-50` | `def _seed_clean_governance_repo` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:53-89` | `def test_preflight_rejects_missing_brace_paths_and_tolerates_new_and_globs` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:92-154` | `def test_preflight_scope_ceiling_override_and_impact_json_merge` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:157-194` | `def test_governance_lint_passes_real_repo_and_flags_drift_fixtures` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:197-230` | `def test_governance_lint_validates_bmad_v7_custom_tomls` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:241-250` | `def test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:254-289` | `def test_governance_ssot_and_agents_diff_read_carveout_within_budgets` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:292-360` | `def test_preflight_filters_diff_excluded_archive_paths_with_segment_boundary` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:363-388` | `def test_preflight_warns_above_1600_estimated_tokens_and_stays_clean_below` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:26-29` | `def _git` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:32-92` | `def _seed_stage_diff_repo` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:95-137` | `def test_stage_diff_writes_under_agent_check_tmp_and_applies_guardrails_excludes` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:140-156` | `def test_stage_diff_custom_out_empty_untracked_and_invalid_base_fail_closed` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:159-246` | `def test_stage_diff_excludes_planning_artifacts_and_dot_paths_with_opt_out` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:250-255` | `def _load_config_utils` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:258-264` | `def _resolve_skill` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:271-275` | `def test_bmad_custom_overrides_pass_schema_check` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:279-299` | `def test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:302-340` | `def test_rules_toml_deduplication_and_non_code_skill_scoping` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:345-372` | `def test_bmad_build_stateless_fixer_precedence_and_worker_hygiene` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:377-398` | `def test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails` |

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/tooling/test_finops_phase0_and_fmt_check.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.finops_helpers)*
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.coverage_gate)*
- `tests/unit/tooling/test_agent_check_output_and_impact.py` [canonical] *(via reverse_import:scripts.agent_check_lib.impact, touched_test:tests/unit/tooling/test_agent_check_output_and_impact.py)*
- `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py` [canonical] *(via reverse_import:scripts.agent_check_lib.impact, reverse_import:scripts.agent_check_lib.stages)*
- `tests/unit/tooling/test_agent_search_and_bounded_exec.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` [canonical; parametrize: `test_classify_model_tier_variants_and_unknown_handling`:L185] *(via reverse_import:scripts.agent_check_lib.token_parser, reverse_import:scripts.agent_token_report)*
- `tests/unit/tooling/test_agent_token_report_sessions_and_inversions.py` [canonical; parametrize: `test_normalize_conv_ids_splits_strips_and_deduplicates`:L65, `test_token_report_aggregates_multi_conv_roots_and_deduplicates_shared_subagents`:L79, `test_token_report_step_index_inversions_in_json_and_markdown`:L172] *(via reverse_import:scripts.agent_check_lib.token_parser, reverse_import:scripts.agent_token_report)*
- `tests/unit/tooling/test_bmod_eng_guardrails.py` [canonical] *(via reverse_import:scripts.agent_check_lib.coverage_gate, reverse_import:scripts.agent_check_lib.gate_runner)*
- `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py` [canonical; parametrize: `test_pre_merge_fast_verdict_reuse_preserves_full_checks_and_tlr_parity`:L127, `test_pre_merge_fast_verdict_reuse_fails_closed_to_all_checks`:L210] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.close_story)*
- `tests/unit/tooling/test_deterministic_gate_runner.py` [canonical; parametrize: `test_should_trigger_site_check_paths`:L92, `test_extract_worker_claim_passed`:L107, `test_zero_trust_rejects_worker_passed_claim_on_gate_failure_or_timeout`:L125] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.coverage_gate)*
- `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` [canonical] *(via reverse_import:scripts.agent_check_lib.impact)*
- `tests/unit/tooling/test_preflight_and_governance_lint.py` [canonical; parametrize: `test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml`:L241] *(via reverse_import:scripts.agent_check, reverse_import:scripts.preflight_story_scope)*
- `tests/unit/tooling/test_runner_budgets_and_hardening.py` [canonical; parametrize: `test_build_diff_cover_patch_branch_and_worktree_scenarios`:L327] *(via reverse_import:scripts.agent_check_lib.bounce, reverse_import:scripts.agent_check_lib.coverage_gate)*
- `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` [canonical] *(via reverse_import:scripts.agent_check_lib.coverage_gate, reverse_import:scripts.agent_check_lib.impact)*
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` [canonical; parametrize: `test_bmad_custom_overrides_pass_schema_check`:L271, `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults`:L279, `test_bmad_build_stateless_fixer_precedence_and_worker_hygiene`:L345, `test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails`:L377] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.stage_diff)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit)*
- `tests/unit/tooling/test_agent_check_receipts_and_bounce.py` [canonical] *(via query-match)*
- `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py` [canonical] *(via query-match)*
- `tests/unit/tooling/test_agent_rules_and_fixture_index.py` [canonical] *(via query-match)*
- `tests/unit/connectors/test_connector_protocol_and_write_preview.py` [canonical] *(via touched_test:tests/unit/connectors/test_connector_protocol_and_write_preview.py)*
- *(+12 more)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_29_1_autonomous_runs_and_finops_pg18.py` [legacy-story-file; shared-topology] *(via query-match)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/12-finops-and-audit-provenance.spec.ts` *(query-match)*
- `apps/web/e2e/20-process-studio-v2-finops-and-log-sink.spec.ts` *(query-match)*
- `apps/web/src/__tests__/story-24-6-packs-counters-microcopy-and-finops.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-29-1-processes-and-finops-scope.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-33-4-cockpit-decision-hub-and-finops.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-6-2-finops-dashboard-kpis-and-modals.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-6-3-finops-cognitive-impact-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-6-4-finops-connector-quotas-and-circuit.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/story-29-1-finops-pills-and-error-guard.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 1 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-011` | Incremental differentiated indexing and tripartite Confluence↔Jira↔Gi… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-020` | Workflow-as-code YAML/JSON and multi-audience artifact templates | feature | live | runtime | UJ-1, UJ-10 | 1 |
| `CAP-023` | Mandatory human anchors and arbitration / tie-break | feature | live | runtime | UJ-5 | 1 |
| `CAP-024` | Upstream What-If challenge and targeted step-N replay | feature | live | runtime | UJ-2, UJ-3, UJ-7 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/finopsAndGatesMockHandlers.ts` | Vitest setup/mock helper module. | `handleFinopsAndGatesRoute` |
| `tests/unit/fakes/in_memory_stores.py` | In-memory test fakes for unit tests (`tests/unit/fakes/`, AD-19, Story 3.2a). | `DeterministicClockFake`, `InMemoryObjectStorageFake`, `InMemoryOutboxRelay`, `InMemorySandboxFake` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |

### 1.3 Acceptance Criteria
_See story verify contract._

### 1.4 I/O, Edge Cases & Design Notes
_No I/O matrix recorded in plan._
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
| L1a | Extend | `tests/unit/tooling/test_{stage_diff_and_bmad_overrides,preflight_and_governance_lint,agent_check_output_and_impact,finops_phase0_and_fmt_check,agent_token_report}.py` | Hermetic `tooling` `L1a` for `REQ-01..REQ-05` (`INV-1`, `INV-2`, `INV-5`, `diff-cover >= 80%`). |
| L1b | N/A | — | CLI only; web and UI untouched. |
| L2 | N/A | — | No API, core, connectors, PG18, or Redis. |
| L3 | N/A | — | No OpenAPI, DTO, or `api-client` changes. |
| L4 | N/A | — | No LLM, RAG, or cassette runtime. |
| Security | N/A | — | No auth/sandbox code; `REQ-03` hardens audits (`INV-1`). |
| L5 | N/A | — | No web journeys or E2E specs affected. |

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
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.71 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/mypy --strict apps/api apps/worker pa…` |
| `lint-tests` | `PASS` | 0 | 8.22 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.57 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python -m pytest tests/unit/test_i18n…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.17 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python -m pytest tests/unit/test_inte…` |
| `lint-imports` | `PASS` | 0 | 0.40 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.07 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/lint_spine.py --worksp…` |
| `rules-lint` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.60 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/lint_agent_governance.…` |
| `fixture-index` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/generate_test_fixture_…` |
| `openapi-check` | `PASS` | 0 | 11.12 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/export_openapi.py --ch…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/generate_vitest_openap…` |
| `coverage-gate` | `PASS` | 0 | 0.25 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python scripts/agent_check_lib/covera…` |
| `diff-cover` | `PASS` | 0 | 0.28 | `/home/romain/Documents/Projects/ORCIA-finops-hardening-wave-3/.venv/bin/python -m diff_cover.diff_cover_tool…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `10,185,238` / `3,213,324` |
| Weighted Cost / Pro Share | `3,279,730.60` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `88.3%` / `4.0%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `55659a77-b512-4a92-92ae-1740642a6c40, 6d840478-ab93-42cb-929f-b623a6531cc3, 952b1bcf-a9ae-4fa4-88ba-8906f5cba325, dd7c296e-39ea-42b0-8014-d…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 59 | 5,820,514 | 90.8% | 66,161 | 1,329,721.80 | 40.5% |
| `gemini-4-hydrogen-tiered-high` | 23 | 1,600,420 | 86.8% | 42,018 | 518,962.60 | 15.8% |
| `gemini-4-neon-high` | 37 | 2,764,304 | 84.1% | 70,482 | 1,431,046.20 | 43.6% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 12 | 1,201,376 |
| `other_tool` | 12 | 1,259,978 |
| `read_docs` | 2 | 40,120 |
| `read_src` | 29 | 1,531,012 |
| `read_test` | 15 | 1,183,239 |
| `run_test_or_check` | 15 | 1,718,831 |
| `shell_explore` | 22 | 1,934,356 |
| `write_docs` | 5 | 584,536 |
| `write_src` | 4 | 420,536 |
| `write_test` | 3 | 311,254 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
`quick` review (`edge-case-hunter` + `verification-gap`, `flash`-only) on staged diff `676258340939`:

- **Fixed (`verification-gap`, `token_discovery.py:180`):** Added `sqlite_only_id` and `prefix_id` assertions in `test_agent_token_report.py` so SQLite lookup is verified independently of JSONL head fallback.
- **Fixed (`verification-gap`, `stage_diff.py:110`):** Asserted `diff-<sha>-signatures.md` includes `src/app.py` and omits `diff_excludes` `.ts` files in `test_stage_diff_and_bmad_overrides.py`.
- **Fixed (`edge-case-hunter`, `token_discovery.py:155-160`):** Short-circuited on explicit mismatched `project_id`/`projectId` records and switched head fallback to boundary-aware regex matching.
- **Fixed (`edge-case-hunter`, `token_discovery.py:145-146`):** Wrapped `_read_head_lines()` in `try/except OSError` inside `_head_matches_project()` to skip vanished/unreadable files.
- **Fixed (`edge-case-hunter`, `agent_token_report.py:362-377`):** Normalized whitespace-only `--project-id` to `None` before selector validation so empty strings fail closed with exit `2`.
- **Fixed (`edge-case-hunter`, `preflight_story_scope.py:172-187`):** Matched CommonMark fence char/length in `_strip_review_triage_log()` and covered nested fences in `test_preflight_and_governance_lint.py`.
