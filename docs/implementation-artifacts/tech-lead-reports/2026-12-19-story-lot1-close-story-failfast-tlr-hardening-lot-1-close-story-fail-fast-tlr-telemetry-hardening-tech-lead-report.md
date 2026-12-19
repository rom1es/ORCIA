---
date: 2026-12-19
story: "lot1-close-story-failfast-tlr-hardening"
domain: "General (feature)"
summary: "Lot 1: close-story Fail-Fast & TLR Telemetry Hardening"
status: built
route: dispatch
baseline_commit: "89dc7033ce2fc14a0fad71bde2856c0248e192b8" # pragma: allowlist secret
review_loop_iteration: 1
---

# lot1-close-story-failfast-tlr-hardening — Lot 1: close-story Fail-Fast & TLR Telemetry Hardening

- **Date**: 2026-12-19
- **Story / Sprint Key**: `lot1-close-story-failfast-tlr-hardening`
- **Capability(ies)**: `none`
- **Author / Context**: Lot 1: close-story Fail-Fast & TLR Telemetry Hardening | Risk: Standard (`medium`)
- **Associated Commits**: `3115bb46`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`, `INV-5`, `R-CORE-11`, `R-CORE-12`, `AD-17`

**Problem:** `close-story` leaked paths into TLR filenames, printed `ORCIA_TRANSCRIPTS_DIR unset` despite `~/.gemini/antigravity/brain` existing, ran heavy suites before `mypy`/`@orcia/ui`/`@orcia/web` typechecks, bounced at `13/14` on missing `coverage.xml` after bounce-mode `full`, and flaked at `1.01s–1.02s` on tooling tests.

**Approach:** Auto-default transcripts dir and sanitize `--story` slugs, prepend fast `mypy` + impacted TS typechecks and missing-`coverage.xml` recovery in `close-story` (extracting helpers for `<= 400` L/file), and add a scoped `2.5s` cap for `tests.unit.tooling.*` while keeping `1.0s` for core/API unit tests.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Targets**: `9` | **Query tokens**: `agent, changes, contracts, diff, gate, parser, playwright, preflight, report, risk, scope, search, shards, stage, tier1, token`
- **Scope Ceiling**: `9/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `scripts/agent_check_lib/changes.py` (`104` L, compact): def `_run_git` (L10-L18), def `detect_changed_files` (L21-L55), def `normalize_file_args` (L58-L78), def `hash_file_bytes` (L81-L89), def `snapshot_dirty_hashes` (L92-L104)
- `scripts/agent_check_lib/gate_contracts.py` (`49` L, compact): def `_norm_rel` (L13-L14), def `should_trigger_site_check` (L17-L26), def `validate_gate_result` (L29-L49)
- `scripts/agent_check_lib/playwright_shards.py` (`297` L, bounded-read required (>200 L)): class `ShardRunResult` (L28-L45), class `PlaywrightShardsVerdict` (L49-L65), def `_write_verdict_atomic` (L68-L80), def `_resolve_scope` (L83-L107), def `discover_playwright_specs` (L110-L124), def `partition_specs_deterministically` (L127-L134), def `_normalize_spec_rel` (L137-L144), def `_walk_suites` (L147-L169), def `_parse_report` (L172-L179), def `extract_executed_specs_from_report` (L182-L186), def `extract_failed_tests_from_report` (L189-L193), def `_read_report` (L196-L204), def `run_playwright_shards` (L207-L297)
- `scripts/agent_check_lib/stage_diff.py` (`193` L, compact): class `StageDiffResult` (L18-L25), def `_run_git` (L28-L35), def `_resolve_base_commit` (L38-L47), def `build_exclude_pathspecs` (L50-L68), def `_diff_untracked_file` (L71-L83), def `stage_filtered_diff` (L86-L147), def `main` (L150-L193)
- `scripts/agent_check_lib/tier1_risk.py` (`306` L, bounded-read required (>200 L)): class `Tier1ModuleCoverage` (L129-L134), def `match_tier1_domain` (L137-L146), def `_parse_rate_percent` (L149-L155), def `_resolve_module_floor` (L158-L169), def `_is_touched_module` (L172-L173), def `evaluate_tier1_coverage_xml` (L176-L306)
- `scripts/agent_check_lib/token_parser.py` (`398` L, bounded-read required (>200 L)): class `ConversationStats` (L61-L82), def `_first_val` (L85-L86), def `_conv_id_from_path` (L89-L98), def `_read_head_lines` (L101-L109), def `_extract_parent_from_text` (L112-L117), def `_extract_parent_from_head` (L120-L137), def `_is_test_path` (L140-L144), def `_is_docs_path` (L147-L154), def `extract_tokens` (L157-L173), def `_parse_calls_field` (L176-L189), def `extract_tool_calls` (L192-L212), def `_read_path_and_range` (L215-L223), def `_is_dup_read` (L226-L240), def `_classify_call` (L243-L257), def `_is_llm_turn_record` (L260-L265), def `analyze_transcript` (L268-L336), def `_canonical_transcripts` (L339-L350), def `_matches` (L353-L365)
- `scripts/agent_search.py` (`184` L, compact): def `load_ignore_patterns` (L51-L60), def `_is_excluded` (L63-L87), def `_rel_posix` (L90-L94), def `search_repo` (L97-L158), def `main` (L161-L180)
- `scripts/agent_token_report.py` (`334` L, bounded-read required (>200 L)): class `CostModelConfig` (L50-L64), def `_coerce_patterns` (L67-L70), def `load_cost_config` (L73-L94), def `classify_model_tier` (L97-L109), def `aggregate_reports` (L112-L201), def `format_markdown` (L204-L265), def `main` (L268-L330)
- `scripts/preflight_story_scope.py` (`227` L, bounded-read required (>200 L)): def `expand_braces` (L54-L73), def `_normalize_candidate` (L76-L92), def `extract_story_paths` (L95-L115), def `load_impact_json` (L118-L138), def `_verdict` (L141-L142), def `evaluate_story_scope` (L145-L189), def `main` (L192-L223)

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/tooling/test_agent_token_report.py` [canonical; parametrize: `test_token_parser_classifies_agent_check_subcommands_and_governance_scripts`:L277, `test_token_parser_counts_r_read_02_full_reads`:L295, `test_token_report_story_scan_checks_50_lines_and_normalizes_separators`:L307] *(via reverse_import:scripts.agent_check_lib.token_parser, reverse_import:scripts.agent_token_report)*
- `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` [canonical; parametrize: `test_classify_model_tier_variants_and_unknown_handling`:L155] *(via reverse_import:scripts.agent_token_report)*
- `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py` [canonical] *(via reverse_import:scripts.agent_check_lib.runner_exec, reverse_import:scripts.agent_check_lib.static_gates)*
- `tests/unit/tooling/test_agent_check_stages.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.receipts)*
- `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py` [canonical] *(via reverse_import:scripts.agent_check_lib.changes, reverse_import:scripts.agent_check_lib.impact)*
- `tests/unit/tooling/test_agent_search.py` [canonical] *(via reverse_import:scripts.agent_search)*
- `tests/unit/tooling/test_agent_search_and_bounded_exec.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_search)*
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` [canonical; parametrize: `test_bmad_custom_overrides_pass_schema_check`:L183, `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults`:L191] *(via reverse_import:scripts.agent_check, reverse_import:scripts.agent_check_lib.stage_diff)*
- *(+17 more)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-031` | Gates agentiques (orthogonalité des modèles, scrub PII, SecretRef DEK… | feature | live | runtime | UJ-6 | 1 |
| `CAP-033` | Actions et transitions Jira multi-projets (staged aux gates) | feature | live | runtime | UJ-3, UJ-6 | 2 |
| `CAP-011` | Indexation différenciée incrémentale et graphe tripartite Confluence↔… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-022` | Agent assistant DAG 5 nœuds (AssistantHarness 5 couches) | feature | live | runtime | UJ-1, UJ-17 | 3 |
| `CAP-030` | Sandbox hors processus bimodale (wasmtime T1 / conteneur T2) et gates… | feature | live | runtime | UJ-6 | 1 |
| `CAP-032` | Gates humaines adaptatives, briefing 4 blocs, validation par découpage | feature | live | runtime | UJ-6 | 2 |
| `CAP-061` | Accostage progressif Jour 0 (1/6) et protections | feature | live | runtime | UJ-13 | 2 |
| `CAP-069` | Page Profil utilisateur (/profile), 4 KPIs tokens/séries, éléments po… | feature | live | runtime | UJ-16 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/finopsAndGatesMockHandlers.ts` | Vitest setup/mock helper module. | `handleFinopsAndGatesRoute` |
| `apps/web/src/__tests__/setup/orgUnitsScopeHelpers.ts` | Vitest setup/mock helper module. | `computeOrgSubtreeAndAncestors`, `countAttachedWorkspacesForUnit`, `getAllMockKnownOrgUsers`, `hydrateMockOrgUnitsFromSetup`, `isMockUserKnown`, `resolveMockOrgActor`, `syncSetupOrgUnitsFromMock` |
| `tests/integration/_shared_topology_fixture.py` | Session-scoped PG18/Redis/SeaweedFS topology and `flock` template cloning helpers. | `SharedIntegrationTopology`, `clone_worker_database_from_template()`, `open_shared_integration_topology()`, `prepare_dbos_template_database()`, `prepare_pg18_template_database()`, `resolve_template_clone_lock_path()`, `resolve_worker_identity()`, `run_alembic_upgrade_head()`, `run_dbos_schema_migrations()` |
| `tests/integration/conftest.py` | Session-scoped PG18 + lazy Redis + SeaweedFS fixtures with xdist worker isolation. | `isolated_worker_pg18_env [@fixture]`, `isolated_worker_redis_env [@fixture]`, `isolated_worker_s3_env [@fixture]`, `shared_integration_topology [@fixture(session)]`, `shared_pg18_topology [@fixture(session)]`, `shared_redis_service [@fixture(session)]`, `shared_seaweedfs_service [@fixture(session)]` |
| `tests/unit/conftest.py` | Shared unit-test fixtures with isolated session-scoped app & cached `RepoSourceIndex`. | `_isolate_seeded_test_app_state [@fixture]`, `repo_source_index [@fixture(session)]`, `seeded_test_app [@fixture(session)]` |
| `tests/unit/fakes/in_memory_assistant_governance.py` | In-memory fake for `AssistantGovernanceStorePort` for unit tests (`tests/unit/fakes/`). | `InMemoryAssistantGovernanceStore` |

**Always:** `INV-5` every touched or new `scripts` file `<= 400` L; `1.0s` cap preserved for non-tooling unit tests; hermetic `L1a` tests; preserve `--allow-partial` and unset-dir `SKIP:` contracts.

**Never:** No API, core, frontend, DB, auth, or sandbox edits; no weakening `1.0s` core/API cap or `diff-cover >= 80%`.

### 1.3 Acceptance Criteria
- REQ-01: Unset `ORCIA_TRANSCRIPTS_DIR` auto-resolves `~/.gemini/antigravity/brain`; path `--story` yields basename-only TLR slug.
- REQ-02: Python or `@orcia/ui`/`@orcia/web` lint/type errors fail `close-story` before `budget` or `full`.
- REQ-03: Python changes with active `last_failure.json` or missing `coverage.xml` run `full --no-skip` before `pre-merge`.
- REQ-04: `tests.unit.tooling.*` enforces `max(max_unit_test_s, 2.5s)`; non-tooling unit tests strictly enforce `1.0s`.
- INV-5: Every modified or new `scripts` file is `<= 400` L.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input | Expected Output | Error Handling |
|---|---|---|---|---|
| REQ-01 | Unset transcripts env | Brain dir exists | Auto-defaults dir, populates TLR §3.4 | Absent omits flag; `0` matches -> `0 conversations matched` |
| REQ-01 | Path `--story` | Prefixed `story-4-foo-plan.md` | Strips dirs, `.md`, `-plan` -> `story-4-foo` | Empty/`.`/`..` falls back to ticket or stem |
| REQ-02 | Pre-check fail | Py or `@orcia/ui`/`@orcia/web` type error | `ruff`, `mypy`, `ts-typecheck` fail first | Non-zero `< 15s`; skips `budget`/`full` |
| REQ-03 | Missing `coverage.xml` | Py diff + bounce or no XML | Runs `full --no-skip` before `pre-merge` | Recovery failure exits non-zero; 0 Py skips |
| REQ-04 | Tooling vs core cap | Tooling `1.45s`, core `1.02s` | Tooling passes (`<= 2.5s`); core fails | Invalid cap raises `ValueError` |

- Trailing default `BudgetConfig.max_tooling_unit_test_s: float | None = None` keeps 4-arg positional test callers intact.
- Emit `ORCIA_TRANSCRIPTS_DIR unset` only when `token_report is None` (`--allow-partial`); reuse `resolve_gate_mypy_targets` (`post-worker`) and `resolve_ts_packages` (`force_all=False`) in new `scripts/agent_check_lib/close_story_helpers.py`.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `token_discovery.py`: add `default_transcripts_dir()`; honor `--plan` and `ANTIGRAVITY_CONVERSATION_ID` when brain dir exists (`REQ-01`).
- [x] `parsers.py`, `renderer.py`, `generate_story_tlr.py`: add `sanitize_story_slug()`, auto-collect missing telemetry when conv IDs + brain dir exist, refine `0 conversations matched` (`REQ-01`).
- [x] Create `scripts/agent_check_lib/close_story_helpers.py`; update `close_story.py` & `agent_check.py`: prepend touched `mypy` + impacted `ts-typecheck:<pkg>`, default `ORCIA_TRANSCRIPTS_DIR`, sanitize `--story`, recover missing `coverage.xml`/bounce via `full --no-skip` (`REQ-02`, `REQ-03`, `INV-5`).
- [x] `budgets.py` & `test_budgets.json`: add `max_tooling_unit_test_duration_s: 2.5` (`max_tooling_unit_test_s: float | None = None`) for `tests.unit.tooling.*` (`REQ-04`).
- [x] Extend `L1a` tooling unit tests (listed in AD-17) for all I/O matrix cases (`AD-17`).

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Targets | Justification |
| :--- | :--- | :--- | :--- |
| L1a | Extend | `tests/unit/tooling/test_close_story.py`, `tests/unit/tooling/test_generate_story_tlr.py`, `tests/unit/tooling/test_budget_ci_override.py`, `tests/unit/tooling/test_agent_token_report.py` | Tooling CLI, TLR slug/telemetry, scoped perf budget |
| L1b | N/A | none | CLI tooling only; no Vitest changes |
| L2 | N/A | none | CLI tooling only; no PG18/API changes |
| L3 | N/A | none | CLI tooling only; no live LLM changes |
| L4 | N/A | none | CLI tooling only; no contract fuzz changes |
| Security | N/A | none | CLI tooling only; no auth/sandbox changes |
| L5 | N/A | none | CLI tooling only; no Playwright E2E changes |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `_bmad/custom/rules.toml` | Modified | `+1 / -1` |
| `tests/unit/test_story_30_2_assistant_conversational_prompt.py` | Modified | `+1 / -7` |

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
tests/unit/test_story_30_2_assistant_conversational_prompt.py | 8 +-------
 1 file changed, 1 insertion(+), 7 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.74 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connectors…` |
| `lint-tests` | `PASS` | 0 | 9.22 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.35 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_and_eng…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.01 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_app_st…` |
| `lint-imports` | `PASS` | 0 | 0.62 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.44 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.22 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 11.55 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |
| `coverage-gate` | `PASS` | 0 | 0.35 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --xml /home/r…` |
| `diff-cover` | `PASS` | 0 | 0.60 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/Documents/P…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `25,247,407` / `7,879,053` |
| Weighted Cost / Pro Share | `6,952,300.75` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `89.4%` / `7.3%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `0dce63ed-3856-4d58-8fff-09ebb0f1b704, 1828a0cc-3598-48aa-a24c-a66336871c5f, 4eea1342-12a1-41ac-9612-e9540e252a75, 76bdbdab-8eb6-4d91-8a83-a…` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 33 | 4,100,242 | 91.3% | 70,593 | 1,015,101.10 | 14.6% |
| `gemini-4-neon-high` | 82 | 8,585,449 | 93.1% | 123,251 | 2,826,164.25 | 40.6% |
| `gemini-helium-high` | 107 | 12,561,716 | 86.3% | 77,584 | 3,111,035.40 | 44.8% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `manage_task` | 1 | 139,567 |
| `no_tool_turn` | 19 | 2,436,317 |
| `other_tool` | 26 | 3,625,175 |
| `read_docs` | 4 | 349,069 |
| `read_src` | 51 | 4,751,972 |
| `read_test` | 29 | 3,094,822 |
| `run_test_or_check` | 27 | 3,197,315 |
| `shell_explore` | 40 | 4,360,295 |
| `write_docs` | 4 | 681,884 |
| `write_src` | 8 | 1,024,075 |
| `write_test` | 13 | 1,586,916 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Lenses run (`quick`, `flash`):** `edge-case-hunter` (4 findings), `verification-gap` (3 findings) on `.agent_check/tmp/diff-89dc7033ce2f.diff` + signatures manifest.
- **Fixed (6):**
  - `edge-case-hunter` #1 (`close_story_helpers.py:has_python_diff_vs_base`): fail closed (`return True`) on `OSError`/`ValueError` when `.git` exists so coverage recovery still runs.
  - `edge-case-hunter` #3 (`close_story.py:run_close_story`): assign `sub_env["ORCIA_TRANSCRIPTS_DIR"] = resolved_tdir` directly instead of `setdefault` so blank/stale env values are overwritten.
  - `edge-case-hunter` #4 (`close_story.py:run_close_story`): fail closed with `full-coverage-recovery` if `coverage.xml` remains missing/empty after `full --no-skip` exits `0`.
  - `verification-gap` #1 (`test_close_story.py:test_close_story_reruns_full_fail_closed`): added `empty_cov` (`0`-byte `coverage.xml`) case; stubbed `full` writes `<coverage/>` for `missing_cov`/`empty_cov`.
  - `verification-gap` #2 (`test_close_story.py:test_close_story_bounce_and_missing_coverage_xml_recovery`): added recovery-success (`Case 2b`) and post-recovery missing-XML fail-closed (`Case 2c`) subcases.
  - `verification-gap` #3 (`test_generate_story_tlr.py:test_generate_story_tlr_sanitizes_story_path_and_distinguishes_zero_matches`): exercised `_auto_collect_token_report` directly with unlinked `token_report.json` and non-existent `plan_conv_id`.
- **Dismissed (1):**
  - `edge-case-hunter` #2 (`generate_story_tlr.py:_auto_collect_token_report`): preserves existing `ORCIA_TRANSCRIPTS_DIR unset` contract verified by `test_generate_story_tlr_allow_partial_and_missing_token_fallback` when neither `plan_conv_id` nor `ANTIGRAVITY_CONVERSATION_ID` is set.
