---
date: 2026-12-22
story: "story-enforce-plan-conv-id-and-orchestrator-cost-attribution"
domain: "Tooling & Governance (feature)"
summary: "Fix 3 (P2): Extract shared `plan_conv_id` and `exec_conv_ids` validation helpers into `scripts/agent_check_lib/token_kpi.py` (with merging helpers in `close_story_helpers.py`), enforce non-placeholde…"
status: built
route: dispatch
baseline_commit: "402f3e628c952a4e2ecafef1f3fe634631801128" # pragma: allowlist secret
review_loop_iteration: 1
---

# story-enforce-plan-conv-id-and-orchestrator-cost-attribution — Enforce plan_conv_id in close_story and Attribute Cost

- **Date**: 2026-12-22
- **Story / Sprint Key**: `story-enforce-plan-conv-id-and-orchestrator-cost-attribution`
- **Capability(ies)**: `REQ-07`, `REQ-08`, `REQ-09`
- **Author / Context**: Fix 3 (P2): Extract shared `plan_conv_id` and `exec_conv_ids` validation helpers into `scripts/agent_check_lib/token_kpi.py` (with merging helpers in `close_story_helpers.py`), enforce non-placeholder `plan_conv_id` in `close_story.py` when a transcripts directory exists, support optional `exec_conv_ids` frontmatter, and strengthen `_bmad/custom/rules.toml` plus `GOVERNANCE-SSOT.md` without editing virgin `.agents/skills/` templates. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-07, REQ-08, REQ-09, INV-1, INV-4, INV-5, OKR-3

**Problem:** `close_story.py` allows missing/placeholder `plan_conv_id` when transcripts exist and ignores `exec_conv_ids`, leaving a `21.2%` TLR §3.4 attribution gap.

**Approach:** Centralize conv helpers in `token_kpi.py` (merging in `close_story_helpers.py`), enforce fail-closed checks in `preflight_story_scope.py` and `close_story.py`, and update `rules.toml` and `GOVERNANCE-SSOT.md`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-22T08:46:07Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-agent-gates-and-finops-closure-hardening/tickets/story-enforce-plan-conv-id-and-orchestrator-cost-attribution.md`
- **Story ID**: `story-enforce-plan-conv-id-and-orchestrator-cost-attribution`
- **Targets**: `11` | **Query tokens**: `and, attribute, close, conv, cost, enforce, plan, req, story`
- **Scope Ceiling**: `11/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `_bmad/custom/rules.toml` (`140` L, compact): *(no top-level exported symbols)*
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`75` L, compact): *(no top-level exported symbols)*
- `scripts/agent_check.py` (`371` L, bounded-read required (>200 L)): 4 symbol(s)
- `scripts/agent_check_lib/close_story.py` (`398` L, bounded-read required (>200 L)): 12 symbol(s)
- `scripts/agent_check_lib/close_story_helpers.py` (`165` L, compact): 14 symbol(s)
- `scripts/agent_check_lib/token_kpi.py` (`272` L, bounded-read required (>200 L)): 18 symbol(s)
- `scripts/agent_token_report.py` (`399` L, bounded-read required (>200 L)): 7 symbol(s)
- `scripts/preflight_story_scope.py` (`397` L, bounded-read required (>200 L)): 9 symbol(s)
- `tests/unit/tooling/test_agent_token_report.py` (`751` L, bounded-read required (>200 L)): 17 symbol(s)
- `tests/unit/tooling/test_close_story.py` (`930` L, bounded-read required (>200 L)): 18 symbol(s)
- `tests/unit/tooling/test_preflight_and_governance_lint.py` (`630` L, bounded-read required (>200 L)): 13 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `scripts/agent_check.py:40-155` | `def _build_parser` |
| `scripts/agent_check.py:158-165` | `def _load_worker_finish` |
| `scripts/agent_check.py:168-249` | `def _dispatch_subcommand` |
| `scripts/agent_check.py:252-367` | `def main` |
| `scripts/agent_check_lib/close_story.py:50-51` | `class CloseStoryError` |
| `scripts/agent_check_lib/close_story.py:55-63` | `class CloseStoryResult` |
| `scripts/agent_check_lib/close_story.py:66-67` | `def _sync_tlr_readme_if_present` |
| `scripts/agent_check_lib/close_story.py:70-73` | `def _run_step_default` |
| `scripts/agent_check_lib/close_story.py:79-100` | `def _can_skip_full_step` |
| `scripts/agent_check_lib/close_story.py:103-131` | `def validate_close_story_preconditions` |
| `scripts/agent_check_lib/close_story.py:134-135` | `def _resolve_plan_arg` |
| `scripts/agent_check_lib/close_story.py:138-139` | `def _resolve_transcripts_dir` |
| `scripts/agent_check_lib/close_story.py:142-143` | `def _resolve_exec_conv_ids` |
| `scripts/agent_check_lib/close_story.py:146-230` | `def build_close_story_steps` |
| `scripts/agent_check_lib/close_story.py:233-372` | `def run_close_story` |
| `scripts/agent_check_lib/close_story.py:375-394` | `def main` |
| `scripts/agent_check_lib/close_story_helpers.py:23-31` | `def sync_tlr_readme_if_present` |
| `scripts/agent_check_lib/close_story_helpers.py:34-42` | `def resolve_close_transcripts_dir` |
| `scripts/agent_check_lib/close_story_helpers.py:45-50` | `def resolve_exec_conv_ids` |
| `scripts/agent_check_lib/close_story_helpers.py:53-58` | `def resolve_plan_arg` |
| `scripts/agent_check_lib/close_story_helpers.py:61-66` | `def resolve_close_touched_files` |
| `scripts/agent_check_lib/close_story_helpers.py:69-85` | `def build_fast_precheck_steps` |
| `scripts/agent_check_lib/close_story_helpers.py:88-99` | `def has_python_diff_vs_base` |
| `scripts/agent_check_lib/close_story_helpers.py:102-104` | `def has_active_bounce_state` |
| `scripts/agent_check_lib/close_story_helpers.py:107-110` | `def has_non_empty_coverage_xml` |
| `scripts/agent_check_lib/close_story_helpers.py:113-117` | `def needs_full_no_skip_for_coverage` |
| `scripts/agent_check_lib/close_story_helpers.py:120-124` | `def needs_coverage_xml_recovery` |
| `scripts/agent_check_lib/close_story_helpers.py:127-131` | `def format_step_failure` |
| `scripts/agent_check_lib/close_story_helpers.py:134-150` | `def build_close_story_parser` |
| `scripts/agent_check_lib/close_story_helpers.py:153-165` | `def build_full_step_cmd` |
| `scripts/agent_check_lib/token_kpi.py:30-40` | `class KpiStatsLike` |
| `scripts/agent_check_lib/token_kpi.py:43-55` | `def unwrap_json_str` |
| `scripts/agent_check_lib/token_kpi.py:58-68` | `def coerce_line_int` |
| `scripts/agent_check_lib/token_kpi.py:71-79` | `def compute_cross_conversation_rereads` |
| `scripts/agent_check_lib/token_kpi.py:82-87` | `def is_test_path` |
| `scripts/agent_check_lib/token_kpi.py:90-96` | `def is_docs_path` |
| `scripts/agent_check_lib/token_kpi.py:99-101` | `def first_val` |
| `scripts/agent_check_lib/token_kpi.py:104-117` | `def parse_iso_timestamp` |
| `scripts/agent_check_lib/token_kpi.py:120-122` | `def extract_record_timestamp` |
| `scripts/agent_check_lib/token_kpi.py:125-131` | `def extract_parent_from_text` |
| `scripts/agent_check_lib/token_kpi.py:134-141` | `def is_edit_file_failure` |
| `scripts/agent_check_lib/token_kpi.py:144-152` | `def extract_created_subagent_id` |
| `scripts/agent_check_lib/token_kpi.py:155-168` | `def extract_send_message_recipient` |
| `scripts/agent_check_lib/token_kpi.py:171-202` | `def record_non_llm_kpi_signals` |
| `scripts/agent_check_lib/token_kpi.py:205-217` | `def count_reused_worker_sessions` |
| `scripts/agent_check_lib/token_kpi.py:220-233` | `def normalize_conv_ids` |
| `scripts/agent_check_lib/token_kpi.py:236-247` | `def record_step_index_transition` |
| `scripts/agent_check_lib/token_kpi.py:250-258` | `def extract_plan_conv_ids` |
| `scripts/agent_token_report.py:51-65` | `class CostModelConfig` |
| `scripts/agent_token_report.py:68-71` | `def _coerce_patterns` |
| `scripts/agent_token_report.py:74-95` | `def load_cost_config` |
| `scripts/agent_token_report.py:98-110` | `def classify_model_tier` |
| `scripts/agent_token_report.py:113-235` | `def aggregate_reports` |
| `scripts/agent_token_report.py:238-328` | `def format_markdown` |
| `scripts/agent_token_report.py:331-395` | `def main` |
| `scripts/preflight_story_scope.py:63-82` | `def expand_braces` |
| `scripts/preflight_story_scope.py:85-102` | `def _normalize_candidate` |
| `scripts/preflight_story_scope.py:105-125` | `def extract_story_paths` |
| `scripts/preflight_story_scope.py:128-152` | `def load_impact_json` |
| `scripts/preflight_story_scope.py:177-196` | `def _strip_review_triage_log` |
| `scripts/preflight_story_scope.py:199-218` | `def _validate_plan_schema` |
| `scripts/preflight_story_scope.py:221-239` | `def _verdict` |
| `scripts/preflight_story_scope.py:242-355` | `def evaluate_story_scope` |
| `scripts/preflight_story_scope.py:358-393` | `def main` |
| `tests/unit/tooling/test_agent_token_report.py:21-23` | `def _write_jsonl` |
| `tests/unit/tooling/test_agent_token_report.py:26-42` | `def _planner` |
| `tests/unit/tooling/test_agent_token_report.py:45-59` | `def test_token_report_graceful_skip_when_env_unset_or_missing_dir` |
| `tests/unit/tooling/test_agent_token_report.py:62-104` | `def test_token_report_handles_edge_records_and_secondary_activities` |
| `tests/unit/tooling/test_agent_token_report.py:107-236` | `def test_token_report_parses_epic31_schema_activities_dupes_and_generated_reads` |
| `tests/unit/tooling/test_agent_token_report.py:239-279` | `def test_token_report_antigravity_planner_response_cache_read_and_multi_conv` |
| `tests/unit/tooling/test_agent_token_report.py:299-305` | `def test_token_parser_classifies_agent_check_subcommands_and_governance_scripts` |
| `tests/unit/tooling/test_agent_token_report.py:328-339` | `def test_token_parser_counts_r_read_02_full_reads` |
| `tests/unit/tooling/test_agent_token_report.py:343-367` | `def test_token_report_story_scan_checks_50_lines_and_normalizes_separators` |
| `tests/unit/tooling/test_agent_token_report.py:370-420` | `def test_token_report_weighted_cost_model_across_tiers_and_markdown` |
| `tests/unit/tooling/test_agent_token_report.py:423-457` | `def test_token_report_custom_cost_config_override` |
| `tests/unit/tooling/test_agent_token_report.py:460-507` | `def test_token_report_fails_closed_without_conv_and_supports_env_plan_and_window` |
| `tests/unit/tooling/test_agent_token_report.py:510-534` | `def test_token_report_cliff_excess_wtu_and_markdown` |
| `tests/unit/tooling/test_agent_token_report.py:537-645` | `def test_token_report_project_id_sqlite_and_jsonl_fallback` |
| `tests/unit/tooling/test_agent_token_report.py:648-666` | `def test_token_report_sub50k_kv_cliff_threshold_and_excess_wtu` |
| `tests/unit/tooling/test_agent_token_report.py:669-710` | `def test_token_report_default_brain_fallback_for_explicit_conv_and_project_id` |
| `tests/unit/tooling/test_agent_token_report.py:713-751` | `def test_default_transcripts_dir_plan_and_env_conv_fallback` |
| `tests/unit/tooling/test_close_story.py:24-74` | `def _seed_close_repo` |
| `tests/unit/tooling/test_close_story.py:77-84` | `def _rec_ok` |
| `tests/unit/tooling/test_close_story.py:88-180` | `def test_close_story_runs_steps_1_through_8_in_order` |
| `tests/unit/tooling/test_close_story.py:183-207` | `def test_close_story_fails_fast_on_step_error` |
| `tests/unit/tooling/test_close_story.py:219-248` | `def test_close_story_aborts_before_running_any_step_on_bad_preconditions` |
| `tests/unit/tooling/test_close_story.py:265-307` | `def test_close_story_forwards_repeated_and_comma_conv_ids` |
| `tests/unit/tooling/test_close_story.py:310-336` | `def test_run_close_story_accepts_comma_conv_string` |
| `tests/unit/tooling/test_close_story.py:339-365` | `def _seed_full_receipt_repo` |
| `tests/unit/tooling/test_close_story.py:368-402` | `def test_close_story_default_runner_uses_per_step_timeouts` |
| `tests/unit/tooling/test_close_story.py:405-434` | `def test_close_story_skips_full_with_valid_fresh_receipt` |
| `tests/unit/tooling/test_close_story.py:449-512` | `def test_close_story_reruns_full_fail_closed` |
| `tests/unit/tooling/test_close_story.py:522-537` | `def test_close_story_fails_before_full_on_invalid_ad17_plan` |
| `tests/unit/tooling/test_close_story.py:540-586` | `def test_close_story_fails_before_full_on_ruff_failure_and_skips_full_on_doc_edit` |
| `tests/unit/tooling/test_close_story.py:589-621` | `def test_close_story_forwards_plan_conv_id_and_never_falls_back_to_story` |
| `tests/unit/tooling/test_close_story.py:625-648` | `def test_close_story_fails_fast_without_exec_conv_when_transcripts_dir_exists` |
| `tests/unit/tooling/test_close_story.py:651-687` | `def test_close_story_syncs_tlr_readme_before_check_docs_and_exit` |
| `tests/unit/tooling/test_close_story.py:690-746` | `def test_close_story_defaults_brain_dir_omits_when_absent_and_sanitizes_story` |
| `tests/unit/tooling/test_close_story.py:749-803` | `def test_close_story_fast_prechecks_mypy_and_ts_fail_fast_before_budget_and_full` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:20-24` | `def _make_files` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:27-50` | `def _seed_clean_governance_repo` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:53-89` | `def test_preflight_rejects_missing_brace_paths_and_tolerates_new_and_globs` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:92-188` | `def test_preflight_scope_ceiling_override_and_impact_json_merge` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:191-228` | `def test_governance_lint_passes_real_repo_and_flags_drift_fixtures` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:231-264` | `def test_governance_lint_validates_bmad_v7_custom_tomls` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:275-284` | `def test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:288-323` | `def test_governance_ssot_and_agents_diff_read_carveout_within_budgets` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:326-394` | `def test_preflight_filters_diff_excluded_archive_paths_with_segment_boundary` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:413-414` | `def _valid_plan_header` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:417-482` | `def test_preflight_warns_above_1600_estimated_tokens_and_stays_clean_below` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:485-579` | `def test_preflight_strips_triage_log_only_outside_fences_and_enforces_plan_schema` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:582-630` | `def test_lot2_rotation_async_tlr_guardrails_and_finops_audit_skill` |

#### 1b. Transitive Blast Radius (1-hop)
- Source: `ast_fallback` (`572.9ms`) | Callers: `0` | Callees: `27` | Fallback: `endpoint_unset`
##### Callees (`27`)
- `scripts/agent_check_lib/bounded_exec.py`
- `scripts/agent_check_lib/budgets.py`
- `scripts/agent_check_lib/changes.py`
- `scripts/agent_check_lib/coverage_gate.py`
- `scripts/agent_check_lib/env.py`
- `scripts/agent_check_lib/finops_helpers.py`
- `scripts/agent_check_lib/fixer_guard.py`
- `scripts/agent_check_lib/gate_contracts.py`
- `scripts/agent_check_lib/gate_runner.py`
- `scripts/agent_check_lib/gitnexus_ast.py`
- `scripts/agent_check_lib/guardrails_config.py`
- `scripts/agent_check_lib/model_catalog.py`
- `scripts/agent_check_lib/output.py`
- `scripts/agent_check_lib/playwright_shards.py`
- `scripts/agent_check_lib/receipts.py`
- `scripts/agent_check_lib/runner_exec.py`
- `scripts/agent_check_lib/stage_diff.py`
- `scripts/agent_check_lib/stages.py`
- `scripts/agent_check_lib/static_gates.py`
- `scripts/agent_check_lib/token_discovery.py`
- *(+7 more)*

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py` [canonical] *(via query-match)*
- `tests/unit/test_story_24_5_accostage_and_inbox_help.py` [legacy-story-file; parametrize: `test_accostage_status_filters_visible_milestones_and_preserves_real_platform_admin_identity`:L153, `test_contextual_help_resolves_inbox_to_dedicated_article_even_with_legacy_assistant_binding`:L303, `test_accostage_blocked_by_profile_is_role_scoped_and_zero_admin_pii`:L358] *(via query-match)*
- `tests/unit/test_story_25_1_personal_workspace_and_accostage.py` [legacy-story-file] *(via query-match)*
- `tests/unit/tooling/test_close_story.py` [canonical; parametrize: `test_close_story_runs_steps_1_through_8_in_order`:L88, `test_close_story_aborts_before_running_any_step_on_bad_preconditions`:L219, `test_close_story_forwards_repeated_and_comma_conv_ids`:L265, `test_close_story_reruns_full_fail_closed`:L449 (+2)] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.close_story)*
- `tests/unit/tooling/test_agent_search_and_bounded_exec.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` [canonical; parametrize: `test_classify_model_tier_variants_and_unknown_handling`:L188] *(via reverse_import:scripts.agent_check_lib.token_kpi, reverse_import:scripts.agent_check_lib.token_parser)*
- `tests/unit/tooling/test_agent_token_report_sessions_and_inversions.py` [canonical; parametrize: `test_normalize_conv_ids_splits_strips_and_deduplicates`:L65, `test_token_report_aggregates_multi_conv_roots_and_deduplicates_shared_subagents`:L79, `test_token_report_step_index_inversions_in_json_and_markdown`:L173] *(via reverse_import:scripts.agent_check_lib.token_kpi, reverse_import:scripts.agent_check_lib.token_parser)*
- `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py` [canonical; parametrize: `test_pre_merge_fast_verdict_reuse_preserves_full_checks_and_tlr_parity`:L127, `test_pre_merge_fast_verdict_reuse_fails_closed_to_all_checks`:L210] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.close_story)*
- `tests/unit/tooling/test_finops_phase0_and_fmt_check.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.finops_helpers)*
- `tests/unit/tooling/test_generate_story_tlr.py` [canonical; parametrize: `test_generate_story_tlr_fails_closed`:L226, `test_sanitize_story_slug_variants`:L409] *(via reverse_import:scripts.generate_story_tlr)*
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.scout_pack)*
- `tests/unit/tooling/test_preflight_and_governance_lint.py` [canonical; parametrize: `test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml`:L275] *(via reverse_import:scripts.agent_check, reverse_import:scripts.preflight_story_scope)*
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` [canonical; parametrize: `test_bmad_custom_overrides_pass_schema_check`:L502, `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults`:L510, `test_bmad_build_stateless_fixer_precedence_and_worker_hygiene`:L576, `test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails`:L608] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.stage_diff)*
- `tests/unit/tooling/test_tlr_mutmut_and_triage.py` [canonical; parametrize: `test_mutmut_results_fails_closed`:L225] *(via reverse_import:scripts.generate_story_tlr)*
- `tests/unit/tooling/test_agent_check_stages.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_finops_audit.py` [canonical] *(via reverse_import:scripts.agent_check_lib.finops_audit_forensics, reverse_import:scripts.agent_check_lib.token_parser)*
- `tests/unit/tooling/test_agent_token_report.py` [canonical; parametrize: `test_token_parser_classifies_agent_check_subcommands_and_governance_scripts`:L299, `test_token_parser_counts_r_read_02_full_reads`:L328, `test_token_report_story_scan_checks_50_lines_and_normalizes_separators`:L343] *(via reverse_import:scripts.agent_check_lib.token_discovery, reverse_import:scripts.agent_check_lib.token_parser)*
- `tests/unit/tooling/test_agent_token_report_read_discipline.py` [canonical; parametrize: `test_unwrap_json_str_handles_plain_and_json_quoted_values`:L46, `test_coerce_line_int_handles_ints_strings_and_invalid_bounds`:L69, `test_token_parser_disjoint_vs_overlapping_pagination_with_json_quoted_args`:L91, `test_token_parser_dollar_anchored_r_read_02_and_generated_paths_quoted_and_unquoted`:L150 (+1)] *(via reverse_import:scripts.agent_check_lib.token_kpi, reverse_import:scripts.agent_check_lib.token_parser)*
- `tests/unit/tooling/test_bmod_eng_guardrails.py` [canonical] *(via reverse_import:scripts.preflight_story_scope)*
- `tests/unit/tooling/test_budget_ci_override.py` [canonical; parametrize: `test_budget_rejects_invalid_env_override_fail_closed`:L47, `test_budget_cli_rejects_non_positive_or_non_finite_override`:L57] *(via reverse_import:scripts.agent_check)*
- *(+8 more)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/test_story_24_5_accostage_and_inbox_help_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/src/__tests__/story-16-4-reflexive-trace-wiring-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-17-1-settings-5-tabs-and-rbac.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-17-2-org-hierarchy-and-modals.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-17-3-iam-accounts-directory-and-bu-leads.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-17-3-iam-accounts-matrix-and-secops-drawer.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-17-4-connectors-account-passthrough-and-rag-referent.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-18-1-workspace-sources-route-modal-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-19-1-ai-models-empty-fields-and-placeholders-guard.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-19-3-ai-models-real-connection-test-and-no-dead-buttons.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-19-5-ai-models-usage-and-active-embedding.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-19-6-assistant-no-embedding-blocking-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-24-5-accostage-routes-navigation-and-day0.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-25-1-personal-workspace-accostage-and-processes.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-29-6-spaces-org-help-and-secondary-convergence.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 2 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-011` | Incremental differentiated indexing and tripartite Confluence↔Jira↔Gi… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-020` | Workflow-as-code YAML/JSON and multi-audience artifact templates | feature | live | runtime | UJ-1, UJ-10 | 1 |
| `CAP-023` | Mandatory human anchors and arbitration / tie-break | feature | live | runtime | UJ-5 | 1 |
| `CAP-024` | Upstream What-If challenge and targeted step-N replay | feature | live | runtime | UJ-2, UJ-3, UJ-7 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `tests/conftest.py` | Global pytest configuration defaulting `ORCIA_ENV` to `"test"` and shared read-only app. | `_enforce_fast_suite_module_env_hermeticity [@fixture(module)]`, `_enforce_fast_suite_socket_hermeticity [@fixture]`, `_isolate_gitnexus_api_url_env [@fixture]`, `_isolate_seeded_test_app_state [@fixture]`, `pytest_collection_finish()`, `pytest_collection_modifyitems()`, `seeded_test_app [@fixture(session)]`, `shared_openapi_schema [@fixture(session)]`, `shared_readonly_fastapi_app [@fixture(session)]` |
| `tests/integration/_story_31_5_fixture.py` | PG18 + SeaweedFS S3 & 8-entity seeding helpers for Story 31.5 integration test (`<= 160 L`). | `pg18_and_seaweed_urls_315 [@fixture]`, `seed_story_31_5_entities()` |
| `tests/unit/fakes/in_memory_stores.py` | In-memory test fakes for unit tests (`tests/unit/fakes/`, AD-19, Story 3.2a). | `DeterministicClockFake`, `InMemoryObjectStorageFake`, `InMemoryOutboxRelay`, `InMemorySandboxFake` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |

**Always:**
- **INV-1:** Keep `close_story.py`, `preflight_story_scope.py`, and all edited Python files `<= 400 L` (acyclic imports).
- **INV-4:** Update `_bmad/custom/rules.toml` and `GOVERNANCE-SSOT.md` only.
- **INV-5:** Extend `L1a` tooling tests; pass `agent_check.py static` (`diff-cover >= 80%`).

**Never:** Edit virgin BMAD templates (`bmad-*`, `bmod-*`), touch Story 4, or accept `plan_conv_id` alone when transcripts exist.

### 1.3 Acceptance Criteria
- REQ-07: Preflight & `close_story` share `token_kpi` helpers; all modified modules `<= 400 L`.
- REQ-08: Active tdir fails closed at `preconditions` on bad `plan_conv_id`, placeholder `exec_conv_ids`, or missing exec conv ID; valid IDs merge deduplicated.
- REQ-09: `rules.toml` & `GOVERNANCE-SSOT.md` enforce `plan_conv_id` and document `exec_conv_ids`; virgin templates untouched.

- **Ticket `verify`**: Updated unit tests in `tests/unit/tooling/test_close_story.py`, `tests/unit/tooling/test_agent_token_report.py`, and `tests/unit/tooling/test_preflight_and_governance_lint.py` pass alongside `.venv/bin/python scripts/agent_check.py static` with all modules `<= 400 L`.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input | Expected | Edge |
|---|---|---|---|---|
| REQ-07 | Placeholders | `""`, `"TBD"`, `"<uuid>"`, `"none"` | Identical rejection via `token_kpi` | Names field |
| REQ-08 | Bad `plan_conv_id` | Active tdir + bad/missing `plan_conv_id` (even w/ `--conv`) | `passed=False`, `failed_step="preconditions"`, `steps_executed=0` | `CloseStoryError` |
| REQ-08 | `plan_conv_id` only | Active tdir + valid `plan_conv_id`, no exec conv | Fails closed on missing execution conv ID | `steps_executed=0` |
| REQ-08 | Merge + absent tdir | List/CSV `exec_conv_ids` + `--conv`; or absent tdir | Deduplicated `--conv` forwarded; absent tdir skips `require_plan_conv_id` | Rejects placeholder `exec_conv_ids` |
| REQ-09 | Rules & SSOT | `rules.toml`, `GOVERNANCE-SSOT.md` | Mandate `plan_conv_id`, document `exec_conv_ids` | Upstream untouched |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/token_kpi.py` -- Export shared conv helpers & extend `resolve_report_conv_ids` (`REQ-07..08`, `INV-1`).
- [x] `scripts/preflight_story_scope.py` -- Delegate `plan_conv_id` & `exec_conv_ids` checks to `token_kpi` (`REQ-07`, `INV-1`).
- [x] `scripts/agent_check_lib/{close_story_helpers,close_story}.py` -- Add conv validation/merge helpers, `frontmatter` param, and `require_plan_conv_id` enforcement (`REQ-07..08`, `INV-1`).
- [x] `_bmad/custom/rules.toml` & `docs/agent-playbooks/GOVERNANCE-SSOT.md` -- Mandate `plan_conv_id` & document `exec_conv_ids` (`REQ-09`, `INV-4`).
- [x] `tests/unit/tooling/{test_close_story,test_agent_token_report,test_preflight_and_governance_lint}.py` -- Split `L624`, fix `L693`, cover matrix & lint (`REQ-07..09`, `INV-5`).

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `test_close_story.py`, `test_agent_token_report.py`, `test_preflight_and_governance_lint.py` | `REQ-07..09`, `INV-1/4/5`, `OKR-3`. |
| L1b/L2/L3/L4/Security/L5 | N/A | None | Tooling & governance docs only. |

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
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.61 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connectors…` |
| `lint-tests` | `PASS` | 0 | 7.80 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.20 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_and_eng…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.57 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_app_st…` |
| `lint-imports` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` |
| `rules-lint` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.33 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 10.68 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |
| `coverage-gate` | `PASS` | 0 | 0.41 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --xml /home/r…` |
| `diff-cover` | `PASS` | 0 | 0.46 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/Documents/P…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `6,144,789` / `1,672,802` |
| Weighted Cost / Pro Share | `1,977,180.60` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `87.5%` / `1.5%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `19e9844a-5a63-4759-8f6f-46f3c8a6735d, 3900151c-5d98-4085-bc90-05ba9ca06186, d372adf7-bbf5-447e-93b9-37868bc7721e` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 10 | 314,315 | 84.3% | 7,103 | 104,288.20 | 5.3% |
| `gemini-4-neon-high` | 22 | 1,737,853 | 87.2% | 55,129 | 891,296.40 | 45.1% |
| `gemini-helium-high` | 37 | 4,092,621 | 87.9% | 31,895 | 981,596.00 | 49.6% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 7 | 742,835 |
| `other_tool` | 8 | 894,847 |
| `read_docs` | 4 | 202,684 |
| `read_src` | 11 | 537,805 |
| `read_test` | 9 | 771,350 |
| `run_test_or_check` | 5 | 505,739 |
| `shell_explore` | 14 | 1,294,292 |
| `write_docs` | 5 | 608,390 |
| `write_src` | 2 | 191,134 |
| `write_test` | 4 | 395,713 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Iteration 1 (`quick` flash lens — `PASS`, `post-worker` 6/6):** Zero `BLOCKER`, `PATCH`, or `NIT` findings across `.agent_check/tmp/diff-402f3e628c95.diff`. Verified `REQ-07..09`, `INV-1` (`token_kpi.py` 323 L, `preflight_story_scope.py` 389 L, `close_story_helpers.py` 216 L, `close_story.py` 388 L), `INV-4` (`.agents/skills/` untouched), and `INV-5` (`L1a` matrix coverage).
