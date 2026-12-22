---
date: 2026-12-22
story: "story-wire-ts-typecheck-and-ui-audits-in-post-worker-gate"
domain: "tooling"
summary: "Fix 1 (P0): Reuse `resolve_ts_packages` in `scripts/agent_check_lib/gate_runner.py` to run `pnpm --filter <pkg> typecheck` (plus transitive `@orcia/web` consumer expansion) and shell-free `*-audit.te…"
status: built
route: dispatch
baseline_commit: "bab049cca6391b79ed7f4d1926fcc40e3c08e1b2" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-wire-ts-typecheck-and-ui-audits-in-post-worker-gate — Wire TS Typecheck and Fast UI Audits in Post-Worker Gate

- **Date**: 2026-12-22
- **Story / Sprint Key**: `story-wire-ts-typecheck-and-ui-audits-in-post-worker-gate`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`
- **Author / Context**: Fix 1 (P0): Reuse `resolve_ts_packages` in `scripts/agent_check_lib/gate_runner.py` to run `pnpm --filter <pkg> typecheck` (plus transitive `@orcia/web` consumer expansion) and shell-free `*-audit.test.ts(x)` Vitest guardrails exclusively in `post-worker` and `post-fixer` profiles, placing pure helpers in `scripts/agent_check_lib/gate_contracts.py` to keep `gate_runner.py <= 400 L` and avoid `pre-merge` duplication. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-01, REQ-02, REQ-03, INV-1, INV-2, INV-5, OKR-1

**Problem:** `post-worker` and `post-fixer` gates skip TS `typecheck` and fast UI Vitest audits, letting frontend regressions slip until `close-story`.

**Approach:** Reuse `resolve_ts_packages` in `gate_runner.py` for `post-worker`/`post-fixer`, add pure consumer-expansion and shell-free audit discovery helpers in `gate_contracts.py`, default `DEBUG_PRINT_LIMIT=1000`, and extend `L1a` tests.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-22T07:55:12Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-agent-gates-and-finops-closure-hardening/tickets/story-wire-ts-typecheck-and-ui-audits-in-post-worker-gate.md`
- **Story ID**: `story-wire-ts-typecheck-and-ui-audits-in-post-worker-gate`
- **Targets**: `10` | **Query tokens**: `and, audits, fast, gate, post, req, typecheck, wire, worker`
- **Scope Ceiling**: `10/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `apps/web/package.json` (`42` L, compact): *(no top-level exported symbols)*
- `apps/web/vitest.config.ts` (`112` L, compact): *(no top-level exported symbols)*
- `packages/api-client/package.json` (`25` L, compact): *(no top-level exported symbols)*
- `packages/ui/package.json` (`42` L, compact): *(no top-level exported symbols)*
- `scripts/agent_check.py` (`371` L, bounded-read required (>200 L)): 4 symbol(s)
- `scripts/agent_check_lib/gate_contracts.py` (`177` L, compact): 11 symbol(s)
- `scripts/agent_check_lib/gate_runner.py` (`367` L, bounded-read required (>200 L)): 9 symbol(s)
- `scripts/agent_check_lib/static_gates.py` (`210` L, bounded-read required (>200 L)): 6 symbol(s)
- `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py` (`392` L, bounded-read required (>200 L)): 8 symbol(s)
- `tests/unit/tooling/test_deterministic_gate_runner.py` (`423` L, bounded-read required (>200 L)): 12 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `scripts/agent_check.py:40-155` | `def _build_parser` |
| `scripts/agent_check.py:158-165` | `def _load_worker_finish` |
| `scripts/agent_check.py:168-249` | `def _dispatch_subcommand` |
| `scripts/agent_check.py:252-367` | `def main` |
| `scripts/agent_check_lib/gate_contracts.py:30-36` | `class GateCheckSpec` |
| `scripts/agent_check_lib/gate_contracts.py:40-54` | `class GateCheckResult` |
| `scripts/agent_check_lib/gate_contracts.py:52-54` | `GateCheckResult.to_dict` |
| `scripts/agent_check_lib/gate_contracts.py:57-58` | `def _norm_rel` |
| `scripts/agent_check_lib/gate_contracts.py:61-70` | `def should_trigger_site_check` |
| `scripts/agent_check_lib/gate_contracts.py:73-93` | `def validate_gate_result` |
| `scripts/agent_check_lib/gate_contracts.py:96-123` | `def run_auto_format` |
| `scripts/agent_check_lib/gate_contracts.py:126-137` | `def extract_worker_claim_passed` |
| `scripts/agent_check_lib/gate_contracts.py:140-145` | `def has_changed_python_sources` |
| `scripts/agent_check_lib/gate_contracts.py:148-167` | `def resolve_gate_mypy_targets` |
| `scripts/agent_check_lib/gate_contracts.py:170-177` | `def format_gate_excerpt` |
| `scripts/agent_check_lib/gate_runner.py:56-75` | `class GateVerdict` |
| `scripts/agent_check_lib/gate_runner.py:73-75` | `GateVerdict.to_dict` |
| `scripts/agent_check_lib/gate_runner.py:78-80` | `def write_verdict_json` |
| `scripts/agent_check_lib/gate_runner.py:83-101` | `def _resolve_pre_merge_coverage_inputs` |
| `scripts/agent_check_lib/gate_runner.py:104-171` | `def _build_gate_plan_impl` |
| `scripts/agent_check_lib/gate_runner.py:174-193` | `def build_gate_plan` |
| `scripts/agent_check_lib/gate_runner.py:196-216` | `def _run_subprocess_with_timeout` |
| `scripts/agent_check_lib/gate_runner.py:219-249` | `def _execute_spec` |
| `scripts/agent_check_lib/gate_runner.py:252-367` | `def run_deterministic_gates` |
| `scripts/agent_check_lib/static_gates.py:35-63` | `def resolve_mypy_targets` |
| `scripts/agent_check_lib/static_gates.py:66-88` | `def resolve_ts_packages` |
| `scripts/agent_check_lib/static_gates.py:91-99` | `def _has_root_package_script` |
| `scripts/agent_check_lib/static_gates.py:102-192` | `def build_static_gates` |
| `scripts/agent_check_lib/static_gates.py:195-205` | `def autofix_touched_python` |
| `scripts/agent_check_lib/static_gates.py:208-210` | `def run_single_cmd` |
| `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py:27-29` | `def _git` |
| `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py:32-98` | `def _init_gate_git_repo` |
| `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py:101-113` | `def _ok_runner` |
| `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py:116-123` | `def _rec_cmd_runner` |
| `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py:127-192` | `def test_pre_merge_fast_verdict_reuse_preserves_full_checks_and_tlr_parity` |
| `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py:210-282` | `def test_pre_merge_fast_verdict_reuse_fails_closed_to_all_checks` |
| `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py:285-336` | `def test_pre_merge_reuse_missing_cov_xml_fails_closed_and_cli_forwards_no_skip` |
| `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py:339-392` | `def test_close_story_no_skip_propagates_to_budget_full_and_disables_fast_verdict_reuse` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:27-31` | `def _ok_gate_result` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:34-63` | `def _make_gate_repo` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:66-77` | `def test_english_dev_audit_excluded_from_impact_but_enforced_in_gate_runner` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:92-93` | `def test_should_trigger_site_check_paths` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:107-110` | `def test_extract_worker_claim_passed` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:125-173` | `def test_zero_trust_rejects_worker_passed_claim_on_gate_failure_or_timeout` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:176-191` | `def test_fails_closed_when_required_binary_or_script_is_missing` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:194-222` | `def test_pre_merge_fails_closed_when_coverage_xml_absent_and_py_changed` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:225-283` | `def test_passing_run_and_cli_gate_entrypoint` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:286-343` | `def test_pre_merge_closure_gates_and_lint_spine_fail_closed` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:346-393` | `def test_pre_merge_git_branch_diff_file_and_coverage_xml_resolution` |
| `tests/unit/tooling/test_deterministic_gate_runner.py:396-423` | `def test_gate_auto_format_and_skip_coverage_flags` |

#### 1b. Transitive Blast Radius (1-hop)
- Source: `ast_fallback` (`510.8ms`) | Callers: `0` | Callees: `22` | Fallback: `endpoint_unset`
##### Callees (`22`)
- `scripts/agent_check_lib/__init__.py`
- `scripts/agent_check_lib/bounded_exec.py`
- `scripts/agent_check_lib/budgets.py`
- `scripts/agent_check_lib/changes.py`
- `scripts/agent_check_lib/close_story.py`
- `scripts/agent_check_lib/coverage_gate.py`
- `scripts/agent_check_lib/env.py`
- `scripts/agent_check_lib/finops_helpers.py`
- `scripts/agent_check_lib/fixer_guard.py`
- `scripts/agent_check_lib/gate_fast_verdict.py`
- `scripts/agent_check_lib/guardrails_config.py`
- `scripts/agent_check_lib/impact.py`
- `scripts/agent_check_lib/playwright_shards.py`
- `scripts/agent_check_lib/receipts.py`
- `scripts/agent_check_lib/runner_exec.py`
- `scripts/agent_check_lib/stage_diff.py`
- `scripts/agent_check_lib/stages.py`
- `scripts/agent_check_lib/token_discovery.py`
- `scripts/agent_search.py`
- `scripts/preflight_story_scope.py`
- *(+2 more)*

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py` [canonical] *(via reverse_import:scripts.agent_check_lib.static_gates)*
- `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py` [canonical; parametrize: `test_pre_merge_fast_verdict_reuse_preserves_full_checks_and_tlr_parity`:L127, `test_pre_merge_fast_verdict_reuse_fails_closed_to_all_checks`:L210] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.close_story)*
- `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py` [canonical] *(via reverse_import:scripts.agent_check_lib.stages)*
- `tests/unit/tooling/test_agent_rules_and_fixture_index.py` [canonical] *(via reverse_import:scripts.agent_check_lib.static_gates)*
- `tests/unit/tooling/test_agent_search_and_bounded_exec.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_coverage_gate_base_rev.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.gate_runner)*
- `tests/unit/tooling/test_deterministic_gate_runner.py` [canonical; parametrize: `test_should_trigger_site_check_paths`:L92, `test_extract_worker_claim_passed`:L107, `test_zero_trust_rejects_worker_passed_claim_on_gate_failure_or_timeout`:L125] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.gate_runner)*
- `tests/unit/tooling/test_finops_phase0_and_fmt_check.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.gate_runner)*
- `tests/unit/tooling/test_preflight_and_governance_lint.py` [canonical; parametrize: `test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml`:L275] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_runner_budgets_and_hardening.py` [canonical; parametrize: `test_build_diff_cover_patch_branch_and_worktree_scenarios`:L327] *(via reverse_import:scripts.agent_check_lib.bounce, reverse_import:scripts.agent_check_lib.stages)*
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` [canonical; parametrize: `test_bmad_custom_overrides_pass_schema_check`:L502, `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults`:L510, `test_bmad_build_stateless_fixer_precedence_and_worker_hygiene`:L576, `test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails`:L608] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_check_stages.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.stages)*
- `tests/unit/tooling/test_bmod_eng_guardrails.py` [canonical] *(via reverse_import:scripts.agent_check_lib.gate_runner)*
- `tests/unit/tooling/test_budget_ci_override.py` [canonical; parametrize: `test_budget_rejects_invalid_env_override_fail_closed`:L47, `test_budget_cli_rejects_non_positive_or_non_finite_override`:L57] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_close_story.py` [canonical; parametrize: `test_close_story_runs_steps_1_through_8_in_order`:L88, `test_close_story_aborts_before_running_any_step_on_bad_preconditions`:L219, `test_close_story_forwards_repeated_and_comma_conv_ids`:L265, `test_close_story_reruns_full_fail_closed`:L449 (+2)] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.close_story)*
- `tests/unit/tooling/test_fixer_guard.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.gate_runner)*
- `tests/unit/tooling/test_golden_defects_parity.py` [canonical] *(via reverse_import:scripts.agent_check_lib.gate_contracts, reverse_import:scripts.agent_check_lib.gate_runner)*
- `tests/unit/tooling/test_playwright_shard_runner.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.playwright_shards)*
- `tests/unit/tooling/test_scout_pack.py` [canonical; parametrize: `test_match_tier1_domain_normalizes_slashes_and_dot_prefix`:L33, `test_build_scout_pack_tags_tier1_modules_from_ssot`:L65, `test_normalize_rel_posix_path_preserves_leading_dots_and_bare_dot`:L99, `test_scout_pack_story_exits_2_on_missing_invalid_or_empty_targets`:L265] *(via reverse_import:scripts.agent_check_lib.gate_contracts, reverse_import:scripts.agent_check_lib.playwright_shards)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/resilience/test_worker_crash_before_ack_and_ordering_postgres18.py` [canonical; shared-topology] *(via query-match)*
- `tests/integration/api/test_ad26_phase3_plugin_assets_and_mcp_apps_postgres18.py` [canonical; shared-topology] *(via query-match)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via query-match)*
- `tests/integration/api/test_git_repo_indexing_pruning_and_rrf_postgres18.py` [canonical; shared-topology] *(via query-match)*
- `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py` [canonical; shared-topology] *(via query-match)*
- `tests/integration/api/test_multi_worker_redis_locks_outbox_hub_postgres18.py` [canonical; shared-topology] *(via query-match)*
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via query-match)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
- `tests/integration/api/test_story_17_3_iam_accounts_and_secops_postgres18.py` [legacy-story-file; standalone-container] *(via query-match)*
- `tests/integration/api/test_story_17_4_connectors_passthrough_and_rag_referent_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
- `tests/integration/api/test_story_18_2_webhooks_outbox_and_freshness_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
- `tests/integration/api/test_story_19_6_alembic_and_rag_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
- `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
- `tests/integration/api/test_story_20_1_org_delegation_and_audit_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
##### Frontend (`Vitest` / `Playwright`)
- Vitest related `apps/web`: `package.json`, `vitest.config.ts`
- Vitest related `packages/api-client`: `package.json`
- Vitest related `packages/ui`: `package.json`
- `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` *(query-match)*
- `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts` *(query-match)*
- `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` *(query-match)*
- `apps/web/src/__tests__/orchestration-rewind-modal-and-gates-view.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-24-1-gates-jira-and-vsm-v2-hydration.test.tsx` *(query-match)*
- `packages/ui/src/__tests__/story-17-1-wireframe-icons-and-shell-rail.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-033` | Multi-project Jira actions and transitions (staged at gates) | feature | live | runtime | UJ-3, UJ-6 | 2 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 2 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-011` | Incremental differentiated indexing and tripartite Confluence↔Jira↔Gi… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-020` | Workflow-as-code YAML/JSON and multi-audience artifact templates | feature | live | runtime | UJ-1, UJ-10 | 1 |
| `CAP-023` | Mandatory human anchors and arbitration / tie-break | feature | live | runtime | UJ-5 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/finopsAndGatesMockHandlers.ts` | Vitest setup/mock helper module. | `handleFinopsAndGatesRoute` |
| `tests/conftest.py` | Global pytest configuration defaulting `ORCIA_ENV` to `"test"` and shared read-only app. | `_enforce_fast_suite_module_env_hermeticity [@fixture(module)]`, `_enforce_fast_suite_socket_hermeticity [@fixture]`, `_isolate_gitnexus_api_url_env [@fixture]`, `_isolate_seeded_test_app_state [@fixture]`, `pytest_collection_finish()`, `pytest_collection_modifyitems()`, `seeded_test_app [@fixture(session)]`, `shared_openapi_schema [@fixture(session)]`, `shared_readonly_fastapi_app [@fixture(session)]` |
| `tests/integration/_shared_topology_fixture.py` | Session-scoped PG18/Redis/SeaweedFS topology and `flock` template cloning helpers. | `SharedIntegrationTopology`, `clone_worker_database_from_template()`, `open_shared_integration_topology()`, `prepare_dbos_template_database()`, `prepare_pg18_template_database()`, `resolve_template_clone_lock_path()`, `resolve_worker_identity()`, `run_alembic_upgrade_head()`, `run_dbos_schema_migrations()` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |

**Always:**
- **INV-1:** Keep `gate_runner.py <= 400 L` (`367 -> ~383 L`) via leaf helpers in `gate_contracts.py`; acyclic DAG (`gate_runner -> static_gates -> gate_contracts`).
- **INV-2:** Gate `ts-typecheck:<pkg>` and `ui-vitest-audits` behind `if profile in {"post-worker", "post-fixer"}:`; never in `pre-merge`.
- **INV-5:** Extend `test_deterministic_gate_runner.py`; pass `test_budget_receipts_and_fast_verdict_reuse.py` and `agent_check.py static` (`diff-cover >= 80%`).
- Normalize `touched_files` with `_norm_rel`; pass sorted explicit POSIX paths (no globs) to `vitest run`.

**Never:**
- Pass raw globs (`*`) to `subprocess`, schedule these in `pre-merge`, edit `static_gates.py`/TS configs, or touch epic tickets `2`, `3`, `4`.

### 1.3 Acceptance Criteria
- REQ-01..03: WHEN TS/UI files change in `post-worker`/`post-fixer`, the planner schedules exact `ts-typecheck:<pkg>` (with transitive `@orcia/web`) and shell-free `ui-vitest-audits` with `DEBUG_PRINT_LIMIT=1000`.
- INV-1/INV-2: `gate_runner.py <= 400 L` with acyclic imports; `pre-merge` schedules neither check and fast-verdict reuse passes.

- **Ticket `verify`**: Unit tests in `tests/unit/tooling/test_deterministic_gate_runner.py` and `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py` confirm TS typecheck, transitive `@orcia/web` expansion, shell-free UI audit discovery, `pre-merge` isolation, and zero-trust contradiction handling; `.venv/bin/python scripts/agent_check.py static` passes.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input | Expected Output | Error / Edge |
|---|---|---|---|---|
| REQ-01 | Web edit | Normalized `@orcia/web` code path (`post-worker`/`post-fixer`) | `ts-typecheck:@orcia/web` (`pnpm --filter @orcia/web typecheck`) | Non-zero/timeout fails gate |
| REQ-02 | Shared pkg edit | `@orcia/ui` or `@orcia/api-client` code path + `apps/web/package.json` | Selected pkg + deduped transitive `@orcia/web` | Absent web manifest omits `@orcia/web` |
| REQ-03 | UI audit trigger | `@orcia/ui`/`@orcia/web` ext in `TS_CODE_EXTS` + audit tests exist | `ui-vitest-audits` (`pnpm --filter @orcia/web exec vitest run <sorted>`), `DEBUG_PRINT_LIMIT=1000` | No audit tests or missing web manifest skips check |
| REQ-03 | Non-UI / docs | `@orcia/api-client`-only or `.md` touch | Client runs typechecks only; `.md` runs neither | No error |
| INV-2 | `pre-merge` | `profile="pre-merge"` + TS/UI files | Zero TS/audit checks; count `15`/`17` & fast-verdict intact | Unchanged |
| INV-5 | Zero-trust | Failing/timeout TS or audit check + worker `passed: True` | `passed is False`, `worker_claim_contradicted is True` | Records code/timeout |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/gate_contracts.py` -- Add `TS_CODE_EXTS = (".ts", ".tsx", ".js", ".mjs", ".json", ".css")`, `expand_ts_consumer_packages(repo_root, selected)`, and `resolve_ui_audit_test_files(repo_root, touched_files)` (normalized `_norm_rel`, sorted `rglob("*")` under `apps/web/src/__tests__` ending `("-audit.test.ts", "-audit.test.tsx")` as web-relative POSIX paths) -- Honors `INV-1`.
- [x] `scripts/agent_check_lib/gate_runner.py` -- Import `resolve_ts_packages`, normalize `touched_files`, append `ts-typecheck:<pkg>` and `ui-vitest-audits` only for `post-worker`/`post-fixer`, and default `DEBUG_PRINT_LIMIT=1000` in `sub_env` -- Delivers `REQ-01..REQ-03`, `INV-1`, `INV-2`.
- [x] `tests/unit/tooling/test_deterministic_gate_runner.py` -- Cover all I/O matrix rows, root manifest trigger, `DEBUG_PRINT_LIMIT` default/override, and `pre-merge` exclusion -- Proves `REQ-01..REQ-03`, `INV-2`, `INV-5`, `OKR-1`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification / Invariant |
|---|---|---|---|
| L1a | Extend | `tests/unit/tooling/test_deterministic_gate_runner.py` | Covers `REQ-01..03`, `INV-2`, `INV-5`, `OKR-1`. |
| L1b | N/A | None | Python CLI tooling only; no web runtime code changed. |
| L2 | N/A | None | No API/DBOS/PG18/Redis/storage touched. |
| L3 | N/A | None | No UI routes or E2E flows changed. |
| L4 | N/A | None | No LLM prompts/agents/cassettes touched. |
| Security | N/A | None | No auth/IAM/SSRF boundary; shell-free argv tested in `L1a`. |
| L5 | N/A | None | No perf/DB hot path changed. |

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
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.85 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connectors…` |
| `lint-tests` | `PASS` | 0 | 7.00 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 11.81 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_and_eng…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.30 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_app_st…` |
| `lint-imports` | `PASS` | 0 | 0.43 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` |
| `rules-lint` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 1.96 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 8.83 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |
| `coverage-gate` | `PASS` | 0 | 0.28 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --xml /home/r…` |
| `diff-cover` | `PASS` | 0 | 0.32 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/Documents/P…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `4,539,930` / `509,080` |
| Weighted Cost / Pro Share | `1,746,347.30` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `84.0%` / `5.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `95c5394b-7476-4754-8c96-e7aae98bc601, a9530cc5-1704-45d7-a06a-2834fc2b7fa4, fdc12884-133b-4230-8412-5d60dd37ae85` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 12 | 475,704 | 86.6% | 11,353 | 150,294.40 | 8.6% |
| `gemini-4-neon-high` | 25 | 1,788,177 | 84.2% | 44,608 | 916,319.40 | 52.5% |
| `gemini-helium-high` | 23 | 2,276,049 | 83.2% | 27,223 | 679,733.50 | 38.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 6 | 571,627 |
| `other_tool` | 9 | 893,453 |
| `read_docs` | 3 | 165,354 |
| `read_src` | 22 | 1,329,923 |
| `read_test` | 6 | 307,561 |
| `run_test_or_check` | 2 | 132,247 |
| `shell_explore` | 5 | 449,804 |
| `write_docs` | 5 | 528,156 |
| `write_src` | 1 | 92,533 |
| `write_test` | 1 | 69,272 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- `quick` (`fdc12884-133b-4230-8412-5d60dd37ae85`): No unmet ACs, broken invariants, or concrete bugs found.
- `tests/unit/tooling/test_deterministic_gate_runner.py` (`423 -> 637 L`) — verdict: `false` (non-defect; rejected). Per `scripts/agent_check_lib/finops_helpers.py:215-216`, `tests/**` is warn-only for `<= 400 L`, and frozen `INV-5` explicitly requires extending `test_deterministic_gate_runner.py`; production files remain well under cap (`gate_contracts.py` `212 L`, `gate_runner.py` `380 L`).
