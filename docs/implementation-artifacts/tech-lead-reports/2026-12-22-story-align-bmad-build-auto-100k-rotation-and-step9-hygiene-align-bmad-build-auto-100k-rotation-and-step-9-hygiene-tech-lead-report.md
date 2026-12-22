---
date: 2026-12-22
story: "story-align-bmad-build-auto-100k-rotation-and-step9-hygiene"
domain: "Governance (chore)"
summary: "Fix 2 (P1): Align `_bmad/custom/bmad-build-auto.toml`, `_bmad/custom/bmad-build.toml`, `_bmad/custom/rules.toml`, `AGENTS.md` (`<= 4096 B`), `docs/agent-playbooks/GOVERNANCE-SSOT.md`, and `docs/strat…"
status: built
route: dispatch
baseline_commit: "cfabba75af17edab3597d6df53a0a59c1f72cbda" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-align-bmad-build-auto-100k-rotation-and-step9-hygiene — Align bmad-build-auto 100k Rotation and Step 9 Hygiene

- **Date**: 2026-12-22
- **Story / Sprint Key**: `story-align-bmad-build-auto-100k-rotation-and-step9-hygiene`
- **Capability(ies)**: `REQ-04`, `REQ-05`, `REQ-06`
- **Author / Context**: Fix 2 (P1): Align `_bmad/custom/bmad-build-auto.toml`, `_bmad/custom/bmad-build.toml`, `_bmad/custom/rules.toml`, `AGENTS.md` (`<= 4096 B`), `docs/agent-playbooks/GOVERNANCE-SSOT.md`, and `docs/strategy/strategie-agentique-hybride.md` with `FIN-01` 2-session split, `Q-08b` Git isolation, lowered `> 100k` tokens / `> 45` turns pre-`close-story` rotation (preserving `> 150k` async timeout guard), and explicit separate Step 9 `run_command` sub-steps banning `&&`. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-04, REQ-05, REQ-06, INV-3, INV-4, INV-5, OKR-2

**Problem:** `bmad-build-auto.toml` lacks `FIN-01` and `Q-08b`, soft rotation (`150k-180k`) fires too late, and Step 9 is narrative prose without unchained `run_command` sub-steps.

**Approach:** Align `bmad-build-auto.toml`, lower soft rotation to `> 100k` / `45t` across 6 files, split Step 9 into `9a`–`9d` (syncing strategy §4.3), and update `L1a` tests.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-22T08:23:21Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-agent-gates-and-finops-closure-hardening/tickets/story-align-bmad-build-auto-100k-rotation-and-step9-hygiene.md`
- **Story ID**: `story-align-bmad-build-auto-100k-rotation-and-step9-hygiene`
- **Targets**: `13` | **Query tokens**: `100k, align, and, auto, bmad, build, hygiene, req, rotation, step`
- **Scope Ceiling**: `13/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `AGENTS.md` (`29` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/bmad-build-auto.toml` (`22` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/bmad-build.toml` (`31` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/rules.toml` (`140` L, compact): *(no top-level exported symbols)*
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`75` L, compact): *(no top-level exported symbols)*
- `docs/strategy/strategie-agentique-hybride.md` (`1099` L, bounded-read required (>200 L)): *(no top-level exported symbols)*
- `scripts/check_agent_rules.py` (`240` L, bounded-read required (>200 L)): 10 symbol(s)
- `scripts/lint_agent_governance.py` (`259` L, bounded-read required (>200 L)): 8 symbol(s)
- `tests/unit/tooling/test_bmad_cli_drift.py` (`378` L, bounded-read required (>200 L)): 13 symbol(s)
- `tests/unit/tooling/test_bmad_tickets_layout.py` (`159` L, compact): 6 symbol(s)
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` (`400` L, bounded-read required (>200 L)): 8 symbol(s)
- `tests/unit/tooling/test_preflight_and_governance_lint.py` (`623` L, bounded-read required (>200 L)): 13 symbol(s)
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` (`629` L, bounded-read required (>200 L)): 15 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `scripts/check_agent_rules.py:30-31` | `class RuleLintError` |
| `scripts/check_agent_rules.py:34-51` | `def _resolve_include_target` |
| `scripts/check_agent_rules.py:54-87` | `def expand_rule_includes` |
| `scripts/check_agent_rules.py:90-106` | `def discover_always_on_rule_files` |
| `scripts/check_agent_rules.py:109-114` | `def discover_playbook_files` |
| `scripts/check_agent_rules.py:117-119` | `def extract_rule_ids` |
| `scripts/check_agent_rules.py:122-126` | `def _rel` |
| `scripts/check_agent_rules.py:129-138` | `def _collect_always_on_total_bytes` |
| `scripts/check_agent_rules.py:141-209` | `def lint_agent_rules` |
| `scripts/check_agent_rules.py:212-236` | `def main` |
| `scripts/lint_agent_governance.py:73-81` | `def _iter_files` |
| `scripts/lint_agent_governance.py:84-93` | `def _check_retired_v6_references` |
| `scripts/lint_agent_governance.py:96-113` | `def _check_threshold_drift` |
| `scripts/lint_agent_governance.py:116-133` | `def _run_bmad_checker` |
| `scripts/lint_agent_governance.py:136-141` | `def _find_skill_dir` |
| `scripts/lint_agent_governance.py:144-216` | `def _check_bmad_v7_customizations` |
| `scripts/lint_agent_governance.py:219-238` | `def lint_agent_governance` |
| `scripts/lint_agent_governance.py:241-255` | `def main` |
| `tests/unit/tooling/test_bmad_cli_drift.py:57-63` | `class CliInvocation` |
| `tests/unit/tooling/test_bmad_cli_drift.py:66-74` | `def _iter_toml_strings` |
| `tests/unit/tooling/test_bmad_cli_drift.py:77-102` | `def _extract_command_tail` |
| `tests/unit/tooling/test_bmad_cli_drift.py:105-120` | `def scan_cli_invocations` |
| `tests/unit/tooling/test_bmad_cli_drift.py:124-136` | `def _capture_help` |
| `tests/unit/tooling/test_bmad_cli_drift.py:139-160` | `def validate_cli_invocations` |
| `tests/unit/tooling/test_bmad_cli_drift.py:257-262` | `def test_wave_a_cli_help_surfaces_expose_contract_flags` |
| `tests/unit/tooling/test_bmad_cli_drift.py:266-278` | `def test_bmad_custom_tomls_have_zero_cli_subcommand_or_flag_drift` |
| `tests/unit/tooling/test_bmad_cli_drift.py:282-291` | `def test_cli_drift_scanner_fails_closed_on_unknown_flag_or_subcommand` |
| `tests/unit/tooling/test_bmad_cli_drift.py:295-305` | `def _resolve_workflow` |
| `tests/unit/tooling/test_bmad_cli_drift.py:309-345` | `def test_orc03_wave_b_contracts_in_bmad_tomls_and_ssot` |
| `tests/unit/tooling/test_bmad_cli_drift.py:348-362` | `def test_always_on_tooling_in_agents_md_and_vitest_debug_print_limit` |
| `tests/unit/tooling/test_bmad_cli_drift.py:365-378` | `def test_wave3_req06_req09_contracts_in_bmad_tomls_and_ssot` |
| `tests/unit/tooling/test_bmad_tickets_layout.py:19-25` | `def _load_tickets_module` |
| `tests/unit/tooling/test_bmad_tickets_layout.py:28-40` | `def _write_epic` |
| `tests/unit/tooling/test_bmad_tickets_layout.py:43-68` | `def test_configured_output_folder_is_not_named_tickets` |
| `tests/unit/tooling/test_bmad_tickets_layout.py:71-87` | `def test_standalone_epic_under_configured_output_folder_has_no_false_parent` |
| `tests/unit/tooling/test_bmad_tickets_layout.py:90-122` | `def test_nested_initiative_coexists_with_standalone_epic_without_collision` |
| `tests/unit/tooling/test_bmad_tickets_layout.py:125-159` | `def test_bmad_custom_contracts_p0_1_and_p0_2` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:41-55` | `def _make_minimal_env` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:58-179` | `def test_p2_5_ssot_overrides_propagate_to_gate_rules_governance_impact_ai_lint_scout_and_tests` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:182-202` | `def test_p2_6_audit_code_defaults_to_cwd_not_parent` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:205-241` | `def test_p2_6_governance_lint_ignores_skills_checks_rules_and_passes_root` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:244-325` | `def test_p2_6_stages_coverage_xml_guard_pg18_receipt_and_skip_docs_site` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:328-347` | `def test_p2_6_coverage_gate_untracked_diff_with_noprefix_and_impact_paths_exist` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:350-379` | `def test_p2_6_audit_tests_and_anti_padding_share_ast_signal_logic` |
| `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py:382-400` | `def test_wave3_req06_07_10_11_governance_and_strategy_sync` |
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
| `tests/unit/tooling/test_preflight_and_governance_lint.py:582-623` | `def test_lot2_rotation_async_tlr_guardrails_and_finops_audit_skill` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:26-29` | `def _git` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:32-92` | `def _seed_stage_diff_repo` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:95-144` | `def test_stage_diff_writes_under_agent_check_tmp_and_applies_guardrails_excludes` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:147-163` | `def test_stage_diff_custom_out_empty_untracked_and_invalid_base_fail_closed` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:166-253` | `def test_stage_diff_excludes_planning_artifacts_and_dot_paths_with_opt_out` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:256-309` | `def test_stage_diff_writes_signature_manifest_for_py_ts_tsx_and_none_when_empty` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:313-416` | `def test_stage_diff_enriches_signatures_with_1hop_ast_and_online_gitnexus` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:419-477` | `def test_stage_diff_respects_diff_excludes_balances_callees_and_skips_empty_neighbors` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:481-486` | `def _load_config_utils` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:489-495` | `def _resolve_skill` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:502-506` | `def test_bmad_custom_overrides_pass_schema_check` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:510-530` | `def test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:533-571` | `def test_rules_toml_deduplication_and_non_code_skill_scoping` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:576-603` | `def test_bmad_build_stateless_fixer_precedence_and_worker_hygiene` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py:608-629` | `def test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails` |

#### 1b. Transitive Blast Radius (1-hop)
- Source: `ast_fallback` (`502.3ms`) | Callers: `0` | Callees: `17` | Fallback: `endpoint_unset`
##### Callees (`17`)
- `scripts/agent_check.py`
- `scripts/agent_check_lib/coverage_gate.py`
- `scripts/agent_check_lib/env.py`
- `scripts/agent_check_lib/gate_runner.py`
- `scripts/agent_check_lib/guardrails_config.py`
- `scripts/agent_check_lib/impact.py`
- `scripts/agent_check_lib/receipts.py`
- `scripts/agent_check_lib/runner_exec.py`
- `scripts/agent_check_lib/stage_diff.py`
- `scripts/agent_check_lib/stages.py`
- `scripts/ai_lint.py`
- `scripts/audit_code.py`
- `scripts/audit_tests.py`
- `scripts/lint_tests.py`
- `scripts/lint_tests_lib/anti_padding.py`
- `scripts/preflight_story_scope.py`
- `scripts/scout_pack.py`

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` [canonical; parametrize: `test_bmad_custom_overrides_pass_schema_check`:L502, `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults`:L510, `test_bmad_build_stateless_fixer_precedence_and_worker_hygiene`:L576, `test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails`:L608] *(via touched_test:tests/unit/tooling/test_stage_diff_and_bmad_overrides.py)*
- `tests/unit/core/test_generic_gate_runners_and_auto_heal.py` [canonical] *(via query-match)*
- `tests/unit/packs/test_story_31_3_ontology_and_autocomplete.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit)*
- `tests/unit/test_git_repo_rag_indexer_and_rrf_hygiene.py` [canonical; parametrize: `test_actor_engine_cipher_embedding_resolution_and_finally_cleanup`:L91] *(via query-match)*
- `tests/unit/test_story_26_2_core_llm_streaming_and_prompt_builder.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_story_26_2_prompt_builder_and_ast_guards.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_story_3_2f_step_executors_invoker_and_finance.py` [legacy-story-file] *(via query-match)*
- `tests/unit/test_story_7_4_post_hoc_audit_and_autonomous_metrics.py` [legacy-story-file] *(via query-match)*
- `tests/unit/tooling/test_impact_precision_and_hub_hygiene.py` [canonical] *(via query-match)*
- `tests/unit/tooling/test_agent_rules_and_fixture_index.py` [canonical] *(via reverse_import:scripts.check_agent_rules)*
- `tests/unit/tooling/test_bmad_cli_drift.py` [canonical; parametrize: `test_wave_a_cli_help_surfaces_expose_contract_flags`:L257] *(via touched_test:tests/unit/tooling/test_bmad_cli_drift.py)*
- `tests/unit/tooling/test_bmad_tickets_layout.py` [canonical] *(via touched_test:tests/unit/tooling/test_bmad_tickets_layout.py)*
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` [canonical] *(via reverse_import:scripts.check_agent_rules, reverse_import:scripts.lint_agent_governance)*
- `tests/unit/tooling/test_preflight_and_governance_lint.py` [canonical; parametrize: `test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml`:L275] *(via reverse_import:scripts.check_agent_rules, reverse_import:scripts.lint_agent_governance)*
- `tests/unit/tooling/test_tlr_mutmut_and_triage.py` [canonical; parametrize: `test_mutmut_results_fails_closed`:L225] *(via reverse_import:scripts.generate_story_tlr)*
- `tests/unit/tooling/test_generate_story_tlr.py` [canonical; parametrize: `test_generate_story_tlr_fails_closed`:L226, `test_sanitize_story_slug_variants`:L409] *(via reverse_import:scripts.generate_story_tlr)*
- `tests/unit/tooling/test_golden_defects_parity.py` [canonical] *(via reverse_import:scripts.check_agent_rules, reverse_import:scripts.generate_story_tlr)*
- `tests/unit/tooling/test_read_waste_governance_rules.py` [canonical; parametrize: `test_build_workflows_enforce_exec_zero_source_read_edit_batching_and_pagination`:L52, `test_review_lenses_enforce_diff_anchored_inspection_without_full_rereads`:L76, `test_arch_orcia_caps_and_narrow_triggers`:L175] *(via reverse_import:scripts.check_agent_rules)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_29_1_autonomous_runs_and_finops_pg18.py` [legacy-story-file; shared-topology] *(via query-match)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` *(query-match)*
- `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` *(query-match)*
- `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` *(query-match)*
- `apps/web/e2e/09-pack-builder-and-contextual-help.spec.ts` *(query-match)*
- `apps/web/e2e/13-epic-7-autonomous-governance-and-supervision.spec.ts` *(query-match)*
- `apps/web/src/__tests__/story-31-6-composer-unlink-and-autocomplete.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-7-1-studio-autonomy-contract-modal-and-f5.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-7-4-autonomous-supervision-and-f5.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-024` | Upstream What-If challenge and targeted step-N replay | feature | live | runtime | UJ-2, UJ-3, UJ-7 | 1 |
| `CAP-052` | Multi-provider LLM abstraction and automatic tier-based routing | feature | live | runtime | UJ-15 | 1 |
| `CAP-066` | Showcase site (/showcase) and standalone static site (auto-sync) | feature | live | runtime | UJ-20 | 1 |
| `CAP-083` | orcia-pack-builder workshop (processes 1-5, generate-and-attach, vali… | feature | live | runtime | UJ-10, UJ-19 | 1 |
| `CAP-201` | Autonomous execution under contract, idempotent event triggers, and p… | feature | live | runtime | UJ-11, UJ-12 | 2 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 2 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |
| `apps/web/src/__tests__/setup/vitestEpic31ComposerMock.ts` | Vitest setup/mock helper module. | `handleVitestEpic31ComposerRoute` |
| `apps/web/src/__tests__/setup/vitestEpic31MockState.ts` | Vitest setup/mock helper module. | `DEFAULT_SDLC_SLOTS`, `EPIC31_TRACE_ID`, `MockEpic31DraftPack`, `MockWsPackState`, `checkAndUnlinkDraftMembership`, `epic31MockStore`, `getEpic31WsState`, `isEpic31Observer`, `resetVitestEpic31PackState`, `seedMockDraftPackForEntity` |
| `apps/web/src/__tests__/setup/vitestEpic31PackHandlers.ts` | Vitest setup/mock helper module. | `handleVitestEpic31PackRoute`, `listMockImportedPacks` |
| `apps/web/src/__tests__/setup/vitestEpic31WorkspacePacksMock.ts` | Vitest setup/mock helper module. | `handleVitestEpic31WorkspacePackRoute` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |

**Always:**
- **INV-3:** `AGENTS.md <= 4096 B`; deduped `persistent_facts`; keep `lint_agent_governance.py` and `check_agent_rules.py` exit `0`.
- **INV-4:** Edit only `_bmad/custom/` and docs (English); preserve `> 150k` timeout guard (`>= 600s`) and `220k`/`65` hard cap.
- **INV-5:** Extend `tests/unit/tooling/` (`L1a`); pass `agent_check.py static`.

**Never:**
- Add `"Approve and stop"`, `"Tiered Reviewer Model Routing"`, or `"R-READ-05"` to `bmad-build-auto.toml` (nor the latter two to `bmad-build.toml`).
- Edit virgin `.agents/skills/{bmad,bmod}-*` or tickets `3`/`4`.

### 1.3 Acceptance Criteria
- REQ-04: Merged `bmad-build-auto` has `FIN-01`, `Q-08b`, `--conv` template, `>= 600s` at `> 150k`, 0 dupes, 0 forbidden tokens.
- REQ-05: All 6 files mandate `> 100k`/`45` (`{plan_file}`, `gate_verdict.json`), keep `> 150k` & `220k`/`65`, omit `180k`; `AGENTS.md <= 4096 B`.
- REQ-06: Step 9 in both TOMLs & §4.4 uses separate `9a`–`9d` calls banning `&&` and `git push`.

- **Ticket `verify`**: `.venv/bin/python scripts/lint_agent_governance.py`, `.venv/bin/python scripts/check_agent_rules.py`, and targeted governance unit tests pass with `AGENTS.md <= 4096 B` and zero duplicate or forbidden tokens in `bmad-build-auto.toml`.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input | Expected | Error / Edge |
|---|---|---|---|---|
| REQ-04 | Merged `bmad-build-auto` | `_resolve_workflow("bmad-build-auto")` | `Exec-A/B`, `Q-08b`, `> 200k`, `idle > 5 min`, `0.35M WtU`, `<plan_uuid>,<exec_a_uuid>,<exec_b_uuid>`, `NotificationTimeoutSeconds`, `600`, `150k`; 0 dupes | Forbidden tokens fail |
| REQ-05 | Rotation (6 files) | `AGENTS.md`, TOMLs, SSOT, strategy | `> 100k`/`45`, `{plan_file}`, `gate_verdict.json`; no `180k`; `150k` guard & `220k`/`65` cap; `<= 4096 B` | Lint fails if `> 4096 B` |
| REQ-06 | Step 9 sub-steps | Both build TOMLs, strategy §4.4 | `9a` `git add`, `9b` `git diff --cached --quiet`, `9c` conditional `git commit`, `9d` `git status --porcelain`; ban `&&`/`git push` | `9b` exit `0` skips `9c` |
| INV-3 | Schema & rules | Lint scripts + override tests | Exit `0`, 0 dupes | Fail closed |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `_bmad/custom/bmad-build-auto.toml` -- Add `FIN-01` & `Q-08b` facts (0 forbidden/dupe tokens), update Step 1 (`--conv`, 11 steps, `> 150k` `>= 600s`), rewrite Step 9 `9a`–`9d` -- `REQ-04..06`.
- [x] `_bmad/custom/{bmad-build,rules}.toml` -- Lower to `> 100k`/`45` (`{plan_file}`, `gate_verdict.json`), rewrite `bmad-build` Step 9 `9a`–`9d` -- `REQ-05..06`.
- [x] `AGENTS.md`, `GOVERNANCE-SSOT.md`, `strategie-agentique-hybride.md` -- Apply `> 100k`/`45` (`<= 4096 B`), sync §4.3 (`ts-typecheck`, `ui-vitest-audits`) & §4.4 (`--conv`, `9a`–`9d`) -- `REQ-05..06`.
- [x] `tests/unit/tooling/` (3 files) -- `180k`->`100k`, no `180k`, merged `bmad-build-auto` checks, `9a`–`9d` + `&&` ban + §4.3 -- `REQ-04..06`, `INV-5`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `test_preflight_and_governance_lint.py`, `test_bmad_cli_drift.py`, `test_bmad_tickets_layout.py` | `REQ-04..06`, `INV-3/5`, `OKR-2`. |
| L1b/L2/L3/L4/Security/L5 | N/A | None | Governance TOMLs, docs, tooling tests only. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `N/A (not run)`
- **Tier-1 Branch Coverage (`coverage-gate`)**: `N/A (not run)`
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
| `mypy` | `PASS` | 0 | 0.62 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connectors…` |
| `lint-tests` | `PASS` | 0 | 8.07 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.49 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_and_eng…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.89 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_app_st…` |
| `lint-imports` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` |
| `rules-lint` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.51 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 11.06 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `3,230,319` / `690,864` |
| Weighted Cost / Pro Share | `1,351,320.20` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `82.2%` / `0.0%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `74d052ef-f102-4985-a8bb-2402921d952a, 79d2394d-03be-4e83-8117-160068fc03be, ba71fbc0-d222-4829-b168-4485f86cf0ac` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 8 | 347,478 | 82.6% | 10,607 | 131,478.20 | 9.7% |
| `gemini-4-neon-high` | 15 | 933,057 | 82.7% | 43,545 | 619,524.90 | 45.9% |
| `gemini-helium-high` | 20 | 1,949,784 | 82.0% | 22,305 | 600,317.10 | 44.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 6 | 557,821 |
| `other_tool` | 5 | 434,155 |
| `read_docs` | 4 | 236,266 |
| `read_src` | 7 | 338,610 |
| `read_test` | 6 | 294,136 |
| `run_test_or_check` | 4 | 312,331 |
| `shell_explore` | 5 | 480,117 |
| `write_docs` | 4 | 400,729 |
| `write_src` | 1 | 91,757 |
| `write_test` | 1 | 84,397 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
None.
- **Review Triage Log**:
- `quick` (`flash` subagent `79d2394d-03be-4e83-8117-160068fc03be`) on `.agent_check/tmp/diff-cfabba75af17.diff`: 0 findings; REQ-04, REQ-05, REQ-06, INV-3, INV-4, and INV-5 verified (`review_loop_iteration: 0`).
