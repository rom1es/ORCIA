---
date: 2026-12-22
story: "story-harden-orcia-finops-audit-cli-and-skill-self-finops"
domain: "Tooling (feature)"
summary: "Fix 4 (Skill orcia-finops-audit): Add `--current-worktree` (exact-path / exact-basename URI matching excluding active `ANTIGRAVITY_CONVERSATION_ID` and subagents) and `--list-projects` to `scripts/ag…"
status: built
route: dispatch
baseline_commit: "5c93dee7b828a2a71292dd949be2f381ac201cae" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-harden-orcia-finops-audit-cli-and-skill-self-finops — Harden orcia-finops-audit CLI and Skill Self-FinOps

- **Date**: 2026-12-22
- **Story / Sprint Key**: `story-harden-orcia-finops-audit-cli-and-skill-self-finops`
- **Capability(ies)**: `REQ-10`, `REQ-11`, `REQ-12`
- **Author / Context**: Fix 4 (Skill orcia-finops-audit): Add `--current-worktree` (exact-path / exact-basename URI matching excluding active `ANTIGRAVITY_CONVERSATION_ID` and subagents) and `--list-projects` to `scripts/agent_finops_audit.py` via `finops_audit_meta.py` and `finops_audit_render.py`, and harden `.agents/skills/orcia-finops-audit/SKILL.md` plus `references/audit-prompt-templates.md` for Turn-1 batched template read, strict tool bans, `<= 2,500` output tokens, and `fast` / Low-Medium effort guidance to cut epic audits to `<= 3` turns / `38k–55k` WtU. | Risk: Standard (`medium`)
- **Associated Commits**: `962ccdd4`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-10, REQ-11, REQ-12, INV-1, INV-5, OKR-4

**Problem:** Epic audits take `10` turns (`236k` WtU) from manual SQLite/`--help`/`grep` lookup, deferred template reads, and `ORCIA` vs `ORCIA-source-code-rag` substring collisions.

**Approach:** Add `--current-worktree` (exact URI path then basename match + active-conv exclusion before `--max-project-convs`) and `--list-projects`; harden ORCIA-owned skill docs.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-22T09:13:50Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-agent-gates-and-finops-closure-hardening/tickets/story-harden-orcia-finops-audit-cli-and-skill-self-finops.md`
- **Story ID**: `story-harden-orcia-finops-audit-cli-and-skill-self-finops`
- **Targets**: `10` | **Query tokens**: `and, audit, cli, finops, harden, orcia, req, self, skill`
- **Scope Ceiling**: `10/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `.agents/skills/orcia-finops-audit/SKILL.md` (`71` L, compact): *(no top-level exported symbols)*
- `.agents/skills/orcia-finops-audit/references/audit-prompt-templates.md` (`45` L, compact): *(no top-level exported symbols)*
- `.agents/skills/orcia-finops-audit/references/audit-report-template.md` (`100` L, compact): *(no top-level exported symbols)*
- `scripts/agent_check_lib/finops_audit_forensics.py` (`343` L, bounded-read required (>200 L)): 4 symbol(s)
- `scripts/agent_check_lib/finops_audit_meta.py` (`275` L, bounded-read required (>200 L)): 6 symbol(s)
- `scripts/agent_check_lib/finops_audit_render.py` (`170` L, compact): 1 symbol(s)
- `scripts/agent_check_lib/token_discovery.py` (`268` L, bounded-read required (>200 L)): 12 symbol(s)
- `scripts/agent_finops_audit.py` (`337` L, bounded-read required (>200 L)): 4 symbol(s)
- `tests/unit/tooling/test_agent_finops_audit.py` (`671` L, bounded-read required (>200 L)): 12 symbol(s)
- `tests/unit/tooling/test_preflight_and_governance_lint.py` (`671` L, bounded-read required (>200 L)): 13 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `scripts/agent_check_lib/finops_audit_forensics.py:71-73` | `def _turn_wtu` |
| `scripts/agent_check_lib/finops_audit_forensics.py:76-102` | `def _classify_cliff_trigger` |
| `scripts/agent_check_lib/finops_audit_forensics.py:105-109` | `def _detect_review_lenses` |
| `scripts/agent_check_lib/finops_audit_forensics.py:112-343` | `def analyze_transcript_forensics` |
| `scripts/agent_check_lib/finops_audit_meta.py:33-43` | `def resolve_summaries_db` |
| `scripts/agent_check_lib/finops_audit_meta.py:46-81` | `def lookup_conversation_metadata` |
| `scripts/agent_check_lib/finops_audit_meta.py:84-109` | `def resolve_project_by_name` |
| `scripts/agent_check_lib/finops_audit_meta.py:112-145` | `def compute_tlr_attribution` |
| `scripts/agent_check_lib/finops_audit_meta.py:148-149` | `def _row` |
| `scripts/agent_check_lib/finops_audit_meta.py:152-275` | `def evaluate_wave3_compliance` |
| `scripts/agent_check_lib/finops_audit_render.py:8-170` | `def format_audit_markdown` |
| `scripts/agent_check_lib/token_discovery.py:20-29` | `def _conv_id_from_path` |
| `scripts/agent_check_lib/token_discovery.py:32-34` | `def _read_head_lines` |
| `scripts/agent_check_lib/token_discovery.py:37-54` | `def _extract_parent_from_head` |
| `scripts/agent_check_lib/token_discovery.py:57-63` | `def _pick_dir_transcript` |
| `scripts/agent_check_lib/token_discovery.py:66-88` | `def _canonical_transcripts` |
| `scripts/agent_check_lib/token_discovery.py:91-102` | `def _matches_transcript` |
| `scripts/agent_check_lib/token_discovery.py:105-143` | `def discover_transcript_files` |
| `scripts/agent_check_lib/token_discovery.py:146-167` | `def _head_matches_project` |
| `scripts/agent_check_lib/token_discovery.py:170-209` | `def resolve_project_conv_ids` |
| `scripts/agent_check_lib/token_discovery.py:215-218` | `def default_transcripts_dir` |
| `scripts/agent_check_lib/token_discovery.py:221-235` | `def resolve_transcripts_dir` |
| `scripts/agent_check_lib/token_discovery.py:238-268` | `def resolve_target_transcripts` |
| `scripts/agent_finops_audit.py:53-76` | `def _extract_git_churn` |
| `scripts/agent_finops_audit.py:79-213` | `def build_audit_bundle` |
| `scripts/agent_finops_audit.py:216-241` | `def _build_parser` |
| `scripts/agent_finops_audit.py:244-333` | `def main` |
| `tests/unit/tooling/test_agent_finops_audit.py:31-34` | `def _write_jsonl` |
| `tests/unit/tooling/test_agent_finops_audit.py:37-50` | `def _make_summaries_db` |
| `tests/unit/tooling/test_agent_finops_audit.py:53-54` | `def _cmd` |
| `tests/unit/tooling/test_agent_finops_audit.py:57-75` | `def _turn` |
| `tests/unit/tooling/test_agent_finops_audit.py:78-154` | `def _sample_records` |
| `tests/unit/tooling/test_agent_finops_audit.py:157-205` | `def test_forensics_matches_token_report_and_classifies_cliffs` |
| `tests/unit/tooling/test_agent_finops_audit.py:208-297` | `def test_sqlite_lookup_and_large_project_guard` |
| `tests/unit/tooling/test_agent_finops_audit.py:300-326` | `def test_tlr_attribution_and_compliance_matrix` |
| `tests/unit/tooling/test_agent_finops_audit.py:329-383` | `def test_cli_markdown_strict_and_git_churn` |
| `tests/unit/tooling/test_agent_finops_audit.py:386-397` | `def test_no_hardcoded_home_paths_in_new_files` |
| `tests/unit/tooling/test_agent_finops_audit.py:400-519` | `def test_async_task_wakeup_cliff_classification_and_precedence` |
| `tests/unit/tooling/test_agent_finops_audit.py:522-671` | `def test_step1_anomalies_dedup_cap_and_omission` |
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
| `tests/unit/tooling/test_preflight_and_governance_lint.py:485-620` | `def test_preflight_strips_triage_log_only_outside_fences_and_enforces_plan_schema` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py:623-671` | `def test_lot2_rotation_async_tlr_guardrails_and_finops_audit_skill` |

#### 1b. Transitive Blast Radius (1-hop)
- Source: `ast_fallback` (`616.3ms`) | Callers: `0` | Callees: `8` | Fallback: `endpoint_unset`
##### Callees (`8`)
- `scripts/agent_check.py`
- `scripts/agent_check_lib/guardrails_config.py`
- `scripts/agent_check_lib/token_kpi.py`
- `scripts/agent_check_lib/token_parser.py`
- `scripts/agent_token_report.py`
- `scripts/check_agent_rules.py`
- `scripts/lint_agent_governance.py`
- `scripts/preflight_story_scope.py`

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit)*
- `tests/unit/tooling/test_agent_finops_audit.py` [canonical] *(via reverse_import:scripts.agent_check_lib.finops_audit_forensics, reverse_import:scripts.agent_check_lib.finops_audit_render)*
- `tests/unit/tooling/test_finops_phase0_and_fmt_check.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.token_parser)*
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_search_and_bounded_exec.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` [canonical; parametrize: `test_classify_model_tier_variants_and_unknown_handling`:L188] *(via reverse_import:scripts.agent_check_lib.token_parser, reverse_import:scripts.agent_token_report)*
- `tests/unit/tooling/test_agent_token_report_sessions_and_inversions.py` [canonical; parametrize: `test_normalize_conv_ids_splits_strips_and_deduplicates`:L65, `test_token_report_aggregates_multi_conv_roots_and_deduplicates_shared_subagents`:L79, `test_token_report_step_index_inversions_in_json_and_markdown`:L173] *(via reverse_import:scripts.agent_check_lib.token_parser, reverse_import:scripts.agent_token_report)*
- `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py` [canonical; parametrize: `test_pre_merge_fast_verdict_reuse_preserves_full_checks_and_tlr_parity`:L127, `test_pre_merge_fast_verdict_reuse_fails_closed_to_all_checks`:L210] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.close_story)*
- `tests/unit/tooling/test_preflight_and_governance_lint.py` [canonical; parametrize: `test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml`:L275] *(via reverse_import:scripts.agent_check, touched_test:tests/unit/tooling/test_preflight_and_governance_lint.py)*
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` [canonical; parametrize: `test_bmad_custom_overrides_pass_schema_check`:L502, `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults`:L510, `test_bmad_build_stateless_fixer_precedence_and_worker_hygiene`:L576, `test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails`:L608] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_tlr_mutmut_and_triage.py` [canonical; parametrize: `test_mutmut_results_fails_closed`:L225] *(via reverse_import:scripts.generate_story_tlr)*
- `tests/unit/tooling/test_agent_check_stages.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_token_report.py` [canonical; parametrize: `test_token_parser_classifies_agent_check_subcommands_and_governance_scripts`:L299, `test_token_parser_counts_r_read_02_full_reads`:L328, `test_token_report_story_scan_checks_50_lines_and_normalizes_separators`:L343] *(via reverse_import:scripts.agent_check_lib.token_discovery, reverse_import:scripts.agent_check_lib.token_parser)*
- `tests/unit/tooling/test_agent_token_report_read_discipline.py` [canonical; parametrize: `test_unwrap_json_str_handles_plain_and_json_quoted_values`:L46, `test_coerce_line_int_handles_ints_strings_and_invalid_bounds`:L69, `test_token_parser_disjoint_vs_overlapping_pagination_with_json_quoted_args`:L91, `test_token_parser_dollar_anchored_r_read_02_and_generated_paths_quoted_and_unquoted`:L150 (+1)] *(via reverse_import:scripts.agent_check_lib.token_parser, reverse_import:scripts.agent_token_report)*
- `tests/unit/tooling/test_budget_ci_override.py` [canonical; parametrize: `test_budget_rejects_invalid_env_override_fail_closed`:L47, `test_budget_cli_rejects_non_positive_or_non_finite_override`:L57] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_close_story.py` [canonical; parametrize: `test_close_story_runs_steps_1_through_8_in_order`:L96, `test_close_story_aborts_before_running_any_step_on_bad_preconditions`:L227, `test_close_story_forwards_repeated_and_comma_conv_ids`:L273, `test_close_story_reruns_full_fail_closed`:L457 (+4)] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.close_story)*
- `tests/unit/tooling/test_coverage_gate_base_rev.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_deterministic_gate_runner.py` [canonical; parametrize: `test_should_trigger_site_check_paths`:L92, `test_extract_worker_claim_passed`:L107, `test_zero_trust_rejects_worker_passed_claim_on_gate_failure_or_timeout`:L125, `test_post_worker_and_fixer_schedule_web_typecheck_with_normalized_paths`:L451 (+4)] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_fixer_guard.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_generate_story_tlr.py` [canonical; parametrize: `test_generate_story_tlr_fails_closed`:L226, `test_sanitize_story_slug_variants`:L409] *(via reverse_import:scripts.generate_story_tlr)*
- *(+2 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/12-finops-and-audit-provenance.spec.ts` *(query-match)*
- `apps/web/e2e/20-process-studio-v2-finops-and-log-sink.spec.ts` *(query-match)*
- `apps/web/e2e/30-epic-30-ux-hardening-and-lifecycle.spec.ts` *(query-match)*
- `apps/web/src/__tests__/anti-jargon-and-secrets-ui-audit.test.ts` *(query-match)*
- `apps/web/src/__tests__/client-error-code-contract-audit.test.ts` *(query-match)*
- `apps/web/src/__tests__/epic-30-ux-hardening-audit.test.ts` *(query-match)*
- `apps/web/src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts` *(query-match)*
- `apps/web/src/__tests__/page-header-structure-and-visual-grammar-audit.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-24-6-packs-counters-microcopy-and-finops.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-29-1-processes-and-finops-scope.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-33-4-cockpit-decision-hub-and-finops.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-6-2-finops-dashboard-kpis-and-modals.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-6-3-finops-cognitive-impact-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-6-4-finops-connector-quotas-and-circuit.test.tsx` *(query-match)*
- `apps/web/src/__tests__/workspaces-en-contributor-and-alert-audit.test.tsx` *(query-match)*
- `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/agents-and-skills-studio-and-governance.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/agents-and-skills.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/story-29-1-finops-pills-and-error-guard.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-083` | orcia-pack-builder workshop (processes 1-5, generate-and-attach, vali… | feature | live | runtime | UJ-10, UJ-19 | 1 |
| `CAP-090` | Agent and skill management, creation, and execution | feature | live | runtime | UJ-9, UJ-19 | 4 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 2 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-011` | Incremental differentiated indexing and tripartite Confluence↔Jira↔Gi… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-020` | Workflow-as-code YAML/JSON and multi-audience artifact templates | feature | live | runtime | UJ-1, UJ-10 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/finopsAndGatesMockHandlers.ts` | Vitest setup/mock helper module. | `handleFinopsAndGatesRoute` |
| `tests/conftest.py` | Global pytest configuration defaulting `ORCIA_ENV` to `"test"` and shared read-only app. | `_enforce_fast_suite_module_env_hermeticity [@fixture(module)]`, `_enforce_fast_suite_socket_hermeticity [@fixture]`, `_isolate_gitnexus_api_url_env [@fixture]`, `_isolate_seeded_test_app_state [@fixture]`, `pytest_collection_finish()`, `pytest_collection_modifyitems()`, `seeded_test_app [@fixture(session)]`, `shared_openapi_schema [@fixture(session)]`, `shared_readonly_fastapi_app [@fixture(session)]` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |

**Always:**
- **INV-1:** Keep `agent_finops_audit.py`, `finops_audit_meta.py`, `finops_audit_render.py`, `token_discovery.py <= 400 L` (acyclic).
- **INV-5:** Extend `L1a` tests; pass `agent_check.py static` (`diff-cover >= 80%`).
- Keep `9` tokens (`fast`, `Low-Medium`, `35k`, `75k`, `3-turn`, `verbatim`, `1,500`, `2,500`, `read-only`) in `SKILL.md` & `audit-prompt-templates.md`, and zero home-path literals in the `7` checked files.

**Never:** Substring-match in `--current-worktree`, bypass `--max-project-convs`, add `.md` files in `orcia-finops-audit`, embed home-path literals, or edit virgin BMAD templates.

### 1.3 Acceptance Criteria
- REQ-10: `--current-worktree` exact-matches `ORCIA`, excludes active conv + subagents before `--max-project-convs`, exits `2` on conflicts/no match; `--list-projects` emits sorted `markdown` or `json`.
- REQ-11: `SKILL.md` & `audit-prompt-templates.md` enforce Turn-1 template read, `--current-worktree`, `--help`/`grep`/`rg`/`sqlite3` bans, `<= 2,500` cap, and `9` tokens.
- REQ-12: `L1a` tests & `static` pass (`7` files, zero home-path literals, Python modules `<= 400 L`).

- **Ticket `verify`**: Unit tests in `tests/unit/tooling/test_agent_finops_audit.py` and `tests/unit/tooling/test_preflight_and_governance_lint.py` verify `--current-worktree`, `--list-projects`, exact-basename collision protection, active-conv exclusion, mutual exclusivity, zero hardcoded home paths across 7 files, and required skill tokens; `scripts/agent_check.py static` and `agent_finops_audit.py --current-worktree --format markdown` run cleanly.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input | Expected | Error |
|---|---|---|---|---|
| REQ-10 | Exact match | `ORCIA` (JSON list or plain URI) & `ORCIA-source-code-rag` | Pass 1 exact path; Pass 2 exact basename (`ORCIA != ORCIA-source-code-rag`) | No match -> `exit 2`, suggest `--list-projects` |
| REQ-10 | Active conv | `ANTIGRAVITY_CONVERSATION_ID` + subagent, cap `1` | Exclude before `--max-project-convs` & discovery; set `scope.excluded_active_conv_id` | Never pass unfiltered `project_id` |
| REQ-10 | List & flags | `--list-projects` (`markdown`/`json` + `--output`) or conflicting flags | Sorted `(-count, project_id)` | Missing DB or conflict -> `exit 2` |
| REQ-11 | Skill docs | `SKILL.md` & Template C | Turn-1 `audit-report-template.md` read, `--current-worktree`, `--help`/`grep`/`rg`/`sqlite3` bans, `<= 2,500` | Keep all `9` tokens |
| REQ-12 | Hygiene | `test_no_hardcoded_home_paths_in_new_files` | `len(targets) == 7`, zero home-path literals | Fail on literal home path |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/{finops_audit_meta,finops_audit_render}.py` -- URI/worktree resolution, `list_projects`, `format_projects_markdown` (`REQ-10`, `INV-1`).
- [x] `scripts/agent_check_lib/token_discovery.py` & `scripts/agent_finops_audit.py` -- `exclude_active_conversation`, `--current-worktree`, `--list-projects`, flag conflicts (`REQ-10`, `INV-1`).
- [x] `.agents/skills/orcia-finops-audit/{SKILL.md,references/audit-prompt-templates.md}` -- Harden protocol & Template C keeping `9` tokens (`REQ-11..12`).
- [x] `tests/unit/tooling/{test_agent_finops_audit,test_preflight_and_governance_lint}.py` -- Cover matrix & 7-file hygiene (`REQ-10..12`, `INV-5`).

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `test_agent_finops_audit.py`, `test_preflight_and_governance_lint.py` | `REQ-10..12`, `INV-1/5`, `OKR-4`. |
| L1b/L2/L3/L4/Security/L5 | N/A | None | Tooling CLI & skill docs only. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `.agents/skills/orcia-finops-audit/SKILL.md` | Modified | `+13 / -12` |
| `.agents/skills/orcia-finops-audit/references/audit-prompt-templates.md` | Modified | `+6 / -5` |
| `docs/implementation-artifacts/bmad/epic-agent-gates-and-finops-closure-hardening/tickets/story-harden-orcia-finops-audit-cli-and-skill-self-finops-plan.md` | Created | `+112 / -0` |
| `scripts/agent_check_lib/finops_audit_meta.py` | Modified | `+120 / -7` |
| `scripts/agent_check_lib/finops_audit_render.py` | Modified | `+22 / -0` |
| `scripts/agent_check_lib/token_discovery.py` | Modified | `+34 / -0` |
| `scripts/agent_finops_audit.py` | Modified | `+77 / -33` |
| `tests/unit/tooling/test_agent_finops_audit.py` | Modified | `+282 / -1` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py` | Modified | `+6 / -0` |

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
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
tests/unit/tooling/test_agent_finops_audit.py      | 283 ++++++++++++++++++++-
 .../tooling/test_preflight_and_governance_lint.py  |   6 +
 2 files changed, 288 insertions(+), 1 deletion(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.59 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connectors…` |
| `lint-tests` | `PASS` | 0 | 7.87 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.12 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_and_eng…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.75 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_app_st…` |
| `lint-imports` | `PASS` | 0 | 0.58 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.18 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.22 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 11.30 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |
| `coverage-gate` | `PASS` | 0 | 0.34 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --xml /home/r…` |
| `diff-cover` | `PASS` | 0 | 0.38 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/Documents/P…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `6,350,757` / `1,098,276` |
| Weighted Cost / Pro Share | `2,037,701.05` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `88.5%` / `7.5%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `1c27352b-9070-4cb2-94ba-c32488e548c7, 5800916a-f971-42e2-8ef2-ebc1c0879dee, 6a49074d-8db6-466b-a4c2-2f92559b11eb` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 8 | 281,730 | 81.5% | 7,446 | 104,761.50 | 5.1% |
| `gemini-4-neon-high` | 19 | 1,372,535 | 83.2% | 58,735 | 869,359.95 | 42.7% |
| `gemini-helium-high` | 43 | 4,696,492 | 90.4% | 47,382 | 1,063,579.60 | 52.2% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 7 | 770,592 |
| `other_tool` | 11 | 1,185,261 |
| `read_docs` | 4 | 276,815 |
| `read_src` | 9 | 560,486 |
| `read_test` | 8 | 387,010 |
| `run_test_or_check` | 5 | 532,719 |
| `shell_explore` | 16 | 1,546,679 |
| `write_docs` | 6 | 710,668 |
| `write_src` | 2 | 201,980 |
| `write_test` | 2 | 178,547 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- `quick` (`6a49074d`, `flash`, anchored on `.agent_check/tmp/diff-5c93dee7b828.diff`): `PASS` — zero unmet ACs/invariants, broken `R-CORE-*` rules, or concrete bugs found. Confirmed `REQ-10..12`, `INV-1` (`<= 400 L`, acyclic), `INV-5`, `9` skill tokens, and `len(targets) == 7` with zero `/home/` literals.
