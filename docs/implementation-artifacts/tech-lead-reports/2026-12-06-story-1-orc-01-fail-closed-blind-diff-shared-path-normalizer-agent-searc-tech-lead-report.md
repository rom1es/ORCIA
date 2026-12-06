---
date: 2026-12-06
story: "1"
domain: "feature"
summary: "Exclude plan/claims/TLR artifacts from stage-diff by default (with --include-planning-artifacts opt-out), fix the .lstrip('./') dot-stripping bug across all 6 script sites via a shared helper, add po…"
status: built
route: dispatch
baseline_commit: "354d34cdb0c046e2481f205f208c5b2c8d1cd022" # pragma: allowlist secret
review_loop_iteration: 0
---

# 1 — ORC-01: Fail-closed blind diff, shared path normalizer, agent_search positional arg, and KPI telemetry

- **Date**: 2026-12-06
- **Story / Sprint Key**: `1`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`, `REQ-04`
- **Author / Context**: Exclude plan/claims/TLR artifacts from stage-diff by default (with --include-planning-artifacts opt-out), fix the .lstrip('./') dot-stripping bug across all 6 script sites via a shared helper, add positional pattern support to agent_search.py, and extend token_parser/agent_token_report with peak-context, edit-failure, and reused-worker KPIs. | Risk: Standard (`medium`)
- **Associated Commits**: `ed5bfc06`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-01, REQ-02, REQ-03, REQ-04, INV-2, INV-4, INV-5, INV-6, OKR-1, OKR-2, OKR-3, OKR-4, OKR-5

**Problem:** `OPT-06` exposed four deterministic tooling gaps: `stage-diff` leaks `*-plan.md`/`tech-lead-reports/` into blind review diffs, `.lstrip("./")` corrupts leading-dot paths (e.g. `.github/workflows/ci.yml`) across 6 scripts, `agent_search.py` rejects positional patterns, and `agent_token_report.py` lacks peak-context, `edit_file`-failure, and reused-worker KPIs.

**Approach:** Deliver all four fixes in two sequential bounded lots (`<= 10` files in Lot 1, `<= 4` files in Lot 2): fail-closed `PLANNING_ARTIFACT_EXCLUDES` in `stage_diff.py`, a single `normalize_rel_posix_path()` helper in `changes.py` wired to all 6 sites, positional + `--pattern` CLI support in `agent_search.py`, and extracted KPI telemetry (`token_kpi.py`, `token_parser.py`, `agent_token_report.py`) verified against unit matrices and the local `OPT-06` transcript.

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

**Always:** `INV-2` (exclude `docs/implementation-artifacts/bmad/**/tickets/*-plan.md`, `*-claims.md`, and `docs/implementation-artifacts/tech-lead-reports/**` by default across tracked and untracked files in `stage_diff.py` with `--include-planning-artifacts` opt-out); `INV-4` (single `normalize_rel_posix_path()` in `changes.py` across all 6 sites preserving leading dots); `INV-5` (deterministic KPI telemetry in JSON + Markdown); `INV-6` (`<= 12` modified files per worker lot); `R-CORE-11` (all files `<= 400 L`).

**Never:** Do not mutate `DEFAULT_DIFF_EXCLUDES` in `guardrails_config.py`, do not break existing `agent_search.py --pattern` or existing 25 JSON keys / `Session Hygiene` / `Weighted Cost` Markdown strings in `agent_token_report.py`, do not modify `core.active_initiative`, and do not touch `_bmad/custom/*` or `GOVERNANCE-SSOT.md` (deferred to `ORC-02`, ticket ref `2`).

### 1.3 Acceptance Criteria
- REQ-01: Default `stage-diff` omits `*-plan.md`, `*-claims.md`, and `tech-lead-reports/**` (tracked+untracked); `--include-planning-artifacts` includes them.
- REQ-02: Zero `.lstrip("./")` calls remain under `scripts/`; leading dots on `.github/...` are preserved.
- REQ-03: Positional and `--pattern` produce identical hits; omitted/conflicting patterns exit non-zero.
- REQ-04: Synthetic fixtures and local `OPT-06` (`--conv 5bae289b`) emit all 5 KPIs in JSON+Markdown, reproducing `reused_worker_session_count == 1`, `edit_file_failure_count == 9`, dev-worker peak `423,847` (`~424k`), and `arch-orcia` peak `274,347` (`~274k`).

- **Ticket `verify`**: .venv/bin/pytest tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_scout_pack.py tests/unit/tooling/test_agent_search.py tests/unit/tooling/test_agent_token_report.py tests/unit/tooling/test_agent_token_report_catalog_and_output.py --no-cov -q and .venv/bin/python scripts/agent_check.py static exit 0.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | Default blind `stage-diff` | Tracked + untracked `*-plan.md`, `*-claims.md`, `tech-lead-reports/*.md`, and `src/a.py` | Diff contains `src/a.py` only; `0` plan/claims/TLR entries | Invalid base rev still exits non-zero |
| REQ-01 | Opt-out flag | Same repo with `--include-planning-artifacts` | Diff includes plan, claims, and TLR changes | No error expected |
| REQ-02 | Hidden-dot paths | `.github/workflows/ci.yml`, `././.github/workflows/ci.yml`, `.\.github\workflows\ci.yml` | Normalizes to `.github/workflows/ci.yml`; `0` false `missing on disk`; dot-path excludes preserved | Empty/whitespace normalizes to `""` |
| REQ-03 | Positional vs flag pattern | `agent_search.py "pat"` vs `--pattern "pat"` vs neither vs conflicting both | Identical hits for positional & `--pattern` | Non-zero `argparse` error on missing or conflicting values |
| REQ-04 | Synthetic KPI telemetry | Root + subagent JSONL with KV-cliff, `edit_file` error (`status=ERROR` / `target content not found`), and reused subagent (`>1` parent invocation or `>=5 min` gap) | Accurate `root_peak_context_tokens`, `max_subagent_peak_context_tokens`, `per_conversation_peaks`, `edit_file_failure_count`, `reused_worker_session_count` in JSON & Markdown | Missing timestamps/errors default safely to `0` |

- **Blind diff & excludes (`stage_diff.py`):** Git 2.43.0 `:(top,glob,exclude)` filters both `git diff` and `git ls-files --others --exclude-standard`. When `include_planning_artifacts=False`, compute `effective_excludes = (*cfg.diff_excludes, *PLANNING_ARTIFACT_EXCLUDES)` and pass it to **both** `build_exclude_pathspecs()` and `StageDiffResult.excludes` (leave `guardrails_config.DEFAULT_DIFF_EXCLUDES` untouched).
- **Absolute-path `/` guard (`preflight_story_scope.py:78-82`):** In `_normalize_candidate()`, check `token.startswith("/")` **before** calling `normalize_rel_posix_path()` so absolute Markdown paths (e.g. `/tmp/x.py`) do not lose `/` and slip past the rejection guard.
- **File-size split (`<= 400 L`):** `token_parser.py` (398L) and `test_agent_token_report.py` (393L) are near ceiling; extract `token_kpi.py` and place Lot 2 tests in `test_agent_token_report_catalog_and_output.py` (252L).
- **KPI formulas & `OPT-06` (`5bae289b`) shapes:** `peak_context_tokens = max(fresh + cached)` across `PLANNER_RESPONSE` turns via `extract_tokens()`. Inspect non-LLM records before `_is_llm_turn_record()` skip: `edit_file_failure_count` matches `type="GENERIC"`, `status="ERROR"` with `"target content not found"` / `"no edits were applied"` (`9` on `f548409d`); `reused_worker_session_count` counts unique subagents invoked `>1` time by parent or receiving a subsequent parent/user turn after `>= 5 min` gap (`PARENT_SENDER_RE` `(?=\s|$)` excludes `<root>/task-N`; `1` on `5bae289b`). Peaks: `f548409d` `423,847`, `a71a749d` `274,347`, full 436-step root `456,381`. Preserve existing `- Session Hygiene:` / `Weighted Cost:` Markdown lines verbatim; render new KPIs on a dedicated bullet + `Per-Conversation Peak Context` table.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/changes.py` -- Add `normalize_rel_posix_path()` (backslash->`/`, strip repeated `./` and leading `/` without stripping bare `.`) & wire `normalize_file_args()` -- `REQ-02`/`INV-4`.
- [x] `scripts/agent_check_lib/stage_diff.py` -- Replace `L55` `.lstrip("./")`, add `PLANNING_ARTIFACT_EXCLUDES`, `include_planning_artifacts: bool = False`, and `--include-planning-artifacts` -- `REQ-01`/`INV-2`.
- [x] `scripts/agent_check_lib/gate_contracts.py` -- Wire `normalize_rel_posix_path()` at `L14` (`_norm_rel`) -- `REQ-02`.
- [x] `scripts/agent_check_lib/playwright_shards.py` -- Wire `normalize_rel_posix_path()` at `L139` (`_normalize_spec_rel`) -- `REQ-02`.
- [x] `scripts/agent_check_lib/tier1_risk.py` -- Wire `normalize_rel_posix_path()` at `L142, L216` -- `REQ-02`.
- [x] `scripts/preflight_story_scope.py` -- Wire `normalize_rel_posix_path()` in `_normalize_candidate()` (after `/` guard), `load_impact_json()` (`L137`), `evaluate_story_scope()` (`L174`) -- `REQ-02`.
- [x] `scripts/agent_search.py` -- Accept positional `pattern_pos` (`nargs="?"`) or `--pattern`; `parser.error()` on missing/conflicting values -- `REQ-03`.
- [x] `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` -- Test tracked+untracked plan/claims/TLR default exclusion, `--include-planning-artifacts`, and leading-dot excludes -- `REQ-01`/`REQ-02`.
- [x] `tests/unit/tooling/test_scout_pack.py` -- Test `normalize_rel_posix_path()` matrix and `.github/workflows/ci.yml` / `././.github/workflows/ci.yml` resolution -- `REQ-02`.
- [x] `tests/unit/tooling/test_agent_search.py` -- Test `main()` positional, `--pattern` parity, missing, and conflicting pattern errors -- `REQ-03`.
- [x] `scripts/agent_check_lib/token_kpi.py` -- Extract `parse_iso_timestamp()`, `is_edit_file_failure()`, parent/subagent message extraction, and deduplicated `count_reused_worker_sessions()` -- `REQ-04`/`R-CORE-11`.
- [x] `scripts/agent_check_lib/token_parser.py` -- Extend `ConversationStats` (`peak_context_tokens`, `edit_file_failure_count`, `parent_message_turns`, `has_reused_turn_gap`, `subagent_invocations`) and hook `token_kpi` in `analyze_transcript()` before `_is_llm_turn_record()` skip -- `REQ-04`.
- [x] `scripts/agent_token_report.py` -- Emit `root_peak_context_tokens`, `max_subagent_peak_context_tokens`, `per_conversation_peaks`, `edit_file_failure_count`, `reused_worker_session_count` in `aggregate_reports()` & `format_markdown()` -- `REQ-04`/`INV-5`.
- [x] `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` -- Add synthetic root+subagent unit tests for all 5 KPIs, `/task-` exclusion, and JSON/Markdown rendering (`<= 400 L`) -- `REQ-04`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Extend | `tests/unit/tooling/{test_stage_diff_and_bmad_overrides,test_scout_pack,test_agent_search,test_agent_token_report*}.py` | Blind diff, path norm, CLI search, KPI telemetry |
| **L1b — TS / Vitest** | N/A | — | N/A: Python developer-tooling scripts only |
| **L2 — PG18 / Redis / S3** | N/A | — | N/A: no database, Redis, or SeaweedFS code touched |
| **L3 — Contract & Conformance** | N/A | — | N/A: no FastAPI/OpenAPI or connector contract change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no LLM prompt or cognitive eval change |
| **Security / Red-Team** | N/A | — | N/A: dev-only CLI tooling; no auth/RBAC/SSRF boundary change |
| **L5 — Playwright E2E** | N/A | — | N/A: no web UI or E2E spec change |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/bmad/epic-agent-orchestration-optimization/tickets/story-orc-01-tooling-blind-diff-path-norm-and-kpi-telemetry-plan.md` | Created | `+126 / -0` |
| `scripts/agent_check_lib/changes.py` | Modified | `+11 / -2` |
| `scripts/agent_check_lib/gate_contracts.py` | Modified | `+2 / -1` |
| `scripts/agent_check_lib/playwright_shards.py` | Modified | `+2 / -1` |
| `scripts/agent_check_lib/stage_diff.py` | Modified | `+22 / -4` |
| `scripts/agent_check_lib/tier1_risk.py` | Modified | `+4 / -2` |
| `scripts/agent_check_lib/token_kpi.py` | Created | `+144 / -0` |
| `scripts/agent_check_lib/token_parser.py` | Modified | `+55 / -61` |
| `scripts/agent_search.py` | Modified | `+22 / -2` |
| `scripts/agent_token_report.py` | Modified | `+44 / -0` |
| `scripts/preflight_story_scope.py` | Modified | `+7 / -5` |
| `tests/unit/tooling/test_agent_search.py` | Modified | `+31 / -0` |
| `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` | Modified | `+148 / -2` |
| `tests/unit/tooling/test_scout_pack.py` | Modified | `+87 / -0` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` | Modified | `+96 / -1` |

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
tests/unit/tooling/test_agent_search.py            |  31 +++++
 .../test_agent_token_report_catalog_and_output.py  | 150 ++++++++++++++++++++-
 tests/unit/tooling/test_scout_pack.py              |  87 ++++++++++++
 .../tooling/test_stage_diff_and_bmad_overrides.py  |  97 ++++++++++++-
 4 files changed, 362 insertions(+), 3 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/ruff format --…` |
| `mypy` | `PASS` | 0 | 0.94 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/mypy --strict…` |
| `lint-tests` | `PASS` | 0 | 12.87 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python scripts…` |
| `english-dev-audit` | `PASS` | 0 | 14.91 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python -m pyte…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.51 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python -m pyte…` |
| `lint-imports` | `PASS` | 0 | 0.59 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.11 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python scripts…` |
| `rules-lint` | `PASS` | 0 | 0.18 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python scripts…` |
| `governance-lint` | `PASS` | 0 | 3.02 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python scripts…` |
| `fixture-index` | `PASS` | 0 | 0.21 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python scripts…` |
| `openapi-check` | `PASS` | 0 | 18.12 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python scripts…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python scripts…` |
| `coverage-gate` | `PASS` | 0 | 0.47 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python scripts…` |
| `diff-cover` | `PASS` | 0 | 0.63 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/orc-01-tooling-blind-diff-telemetry/.venv/bin/python -m diff…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `18,683,533` / `5,318,123` |
| Weighted Cost / Pro Share | `4,578,616.85` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `90.9%` / `7.2%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `0e8f0fa9-98e2-43d0-9980-c0baa89dbb6b, 13db3ee4-3f6a-415f-ae2b-b0fd7867380d, 3a93b28f-d4ed-4267-9bb7-3f2105c07564, 51aa5046-5e4e-4bff-87bc-6…` |
| Always-On Rule Bytes | `AGENTS.md=3791 B`, `always-on=3802 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 68 | 9,908,526 | 93.3% | 38,580 | 1,742,915.70 | 38.1% |
| `gemini-4-hydrogen-tiered-high` | 97 | 6,410,744 | 89.6% | 162,721 | 1,890,398.10 | 41.3% |
| `gemini-4-hydrogen-tiered-xhigh` | 10 | 886,871 | 83.5% | 22,584 | 310,943.30 | 6.8% |
| `gemini-4-neon-high` | 15 | 1,477,392 | 85.3% | 19,783 | 634,359.75 | 13.8% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 28 | 3,481,868 |
| `other_tool` | 18 | 2,286,413 |
| `poll_task` | 2 | 362,440 |
| `read_docs` | 4 | 208,513 |
| `read_src` | 42 | 3,662,633 |
| `read_test` | 23 | 1,552,596 |
| `run_test_or_check` | 28 | 3,126,140 |
| `shell_explore` | 29 | 2,540,568 |
| `write_docs` | 5 | 621,533 |
| `write_src` | 3 | 201,442 |
| `write_test` | 8 | 639,387 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `edge-case-hunter`, `verification-gap`, `arch-orcia`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
| Lens | Location | Claim Summary | Verdict | Route / Disposition | Evidence / Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `edge-case-hunter` / `arch-orcia` | `scripts/agent_search.py:164-190` | `--path <dir> <pos>` consumes `<pos>` into `--path` (`nargs='*'`) | `low` | Reject | Standard `argparse` behavior; avoiding it requires custom parsing complexity while documented usage puts pattern first or uses `--pattern`. |
| `edge-case-hunter` | `scripts/preflight_story_scope.py:79-81` | `\tmp\x.py` bypasses `startswith("/")` before `normalize_rel_posix_path()` | `low` | `patch` | Confirmed at L79-81; trivial fix: check `token.startswith(("/", "\\"))` before normalization. |
| `edge-case-hunter` | `scripts/agent_check_lib/stage_diff.py:61-70` | Exclude `.` or `./.` normalizes to `.` and emits `:(top,exclude).` | `medium` | `patch` | Confirmed at L61-70; `.lstrip("./")` previously skipped `.`/`./.`; trivial fix: `if not cleaned or cleaned == ".": continue`. |
| `verification-gap` | `scripts/agent_check_lib/token_kpi.py:71-144` | `subagent_invocations > 1` & `parent_message_turns > 1` not isolated from `has_reused_turn_gap` | `medium` | `patch` | Pre-verified; add isolated test cases in `test_agent_token_report_catalog_and_output.py` (`<= 400 L`). |
| `verification-gap` | `scripts/preflight_story_scope.py:138,176` | `load_impact_json` & `evaluate_story_scope(impact_files=...)` lack leading-dot tests | `medium` | `patch` | Pre-verified; add assertions in `test_scout_pack.py` for `./.github/workflows/ci.yml` & `.\.github\workflows\ci.yml`. |
| `arch-orcia` | `tests/unit/tooling/test_agent_token_report_catalog_and_output.py:397` | File at 397 L (3 lines below 400 L ceiling) | `false` | Reject (Note) | Currently `397 <= 400` L (`R-CORE-11` satisfied); patch worker will compact lines to stay `<= 400` L. |
