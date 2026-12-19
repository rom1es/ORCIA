---
date: 2026-12-19
story: "lot2-finops-rotation-guardrails-cliff-taxonomy"
domain: "FinOps & Agent Governance (feature)"
summary: "Lot 2: Rotation Guardrails, async_task_wakeup_cold_miss & FinOps Audit"
status: built
route: dispatch
baseline_commit: "46d354dc4e8af541056f058844e04848f22662c0" # pragma: allowlist secret
review_loop_iteration: 0
---

# lot2-finops-rotation-guardrails-cliff-taxonomy — Lot 2: Rotation Guardrails, async_task_wakeup_cold_miss & FinOps Audit

- **Date**: 2026-12-19
- **Story / Sprint Key**: `lot2-finops-rotation-guardrails-cliff-taxonomy`
- **Capability(ies)**: `none`
- **Author / Context**: Lot 2: Rotation Guardrails, async_task_wakeup_cold_miss & FinOps Audit | Risk: Standard (`low`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`low`)
**Traces:** `REQ-01`, `REQ-02`, `REQ-03`, `INV-5`, `R-CORE-11`, `R-CORE-12`, `R-CORE-13`, `AD-17`

**Problem:** Remaining `AD-26`, `E2E-UJ`, and `42fcf42a` findings: (1) async task-wakeup cold misses bucket into `other_cold_miss`; (2) long sessions (incl. Playwright E2E debug loops) exceed `180k–220k`, short `NotificationTimeoutSeconds` on `close-story` at `> 150k` causes double `0%`-hit cliffs, and non-docs/config merges risk skipping committed TLRs; (3) routine `orcia-finops-audit` runs cost `~158k WtU` (4 turns).

**Approach:** Add `async_task_wakeup_cold_miss` cliff taxonomy, encode rotation/async-wait/TLR guardrails in `AGENTS.md` (`<= 4,096 B`) + BMAD configs, and optimize `orcia-finops-audit` with Step 1 1-line anomaly summaries (max 3) and `fast`/Low-Medium verbatim-table guidance.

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

**Always:** `INV-5` modified Python `<= 400` L; `AGENTS.md <= 4,096 B`; always-on `<= 20,480 B`; preserve `model_switch_plan_to_exec`, `idle_ttl_expiry`, `other_cold_miss`; `L1a` tooling tests only.

**Never:** No edits under `apps/`, `packages/`, DB, auth, or sandbox; no weakening governance caps or existing cliff categories.

### 1.3 Acceptance Criteria
- REQ-01: Task-wakeup cliff -> `async_task_wakeup_cold_miss`; `model_switch_*`, `idle_ttl_expiry`, `other_cold_miss` unchanged.
- REQ-02: Guardrails present across `AGENTS.md <= 4,096 B`, BMAD TOMLs, SSOT; `check_agent_rules.py` & `lint_agent_governance.py` exit `0`.
- REQ-03: Step 1 Markdown emits 1-line `(step_index, model, tools)` for `<= 3` anomalies; skill/templates encode `fast`/Low-Medium & verbatim tables.
- INV-5: All modified Python files `<= 400` L.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input | Expected Output | Error Handling |
|---|---|---|---|---|
| REQ-01 | Task wakeup cliff | `SYSTEM_MESSAGE` `sender=<conv>/task-*` + same-model cliff (`gap < 300s`/`None`) | `async_task_wakeup_cold_miss`; `async_task_wakeup_cliff_count += 1` | `model_switch_*`/`idle_ttl_expiry` win; `USER_INPUT` resets flag |
| REQ-01 | Non-task cliff | Same-model cliff without task wakeup or after `sender=<uuid>` | `other_cold_miss` | Non-`SYSTEM_MESSAGE` text ignored |
| REQ-02 | Governance caps | Updated `AGENTS.md`, BMAD TOMLs, SSOT | Rules & governance linters exit `0` | Fail if `AGENTS.md > 4,096 B` or TOML invalid |
| REQ-03 | Step 1 anomalies | `unrecognized_model`/`other_cold_miss`/`async_task_wakeup_cold_miss` | 1-line `(kind, conv:step, model, tools)` up to `3` | `> 3` capped at `3`; `0` omits section |
| REQ-03 | Audit skill | Updated skill & prompt templates | `fast`/Low-Medium (`35k–75k WtU`) + verbatim tables | Keeps word-cap & read-only rules |

- Regex `r"\bsender=[^\s/]+/task-[^\s\]>\"']+"` (`re.I`); deduplicate `unrecognized_model` per `(conv_id, model)` before `[:3]`; keep `AGENTS.md` delta `<= 220 B`.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `token_parser.py` & `finops_audit_forensics.py`: task-wakeup detection, `async_task_wakeup_cold_miss`, and `anomalies` (`REQ-01`, `REQ-03`).
- [x] `agent_finops_audit.py` & `finops_audit_render.py`: wire & render `anomalies[:3]` (`REQ-03`, `INV-5`).
- [x] `AGENTS.md`, `_bmad/custom/bmad-build.toml`, `_bmad/custom/rules.toml`, `GOVERNANCE-SSOT.md`: rotation, async-wait, TLR-merge guardrails (`REQ-02`).
- [x] `SKILL.md` & `audit-prompt-templates.md`: `fast`/Low-Medium & verbatim-table guidance (`REQ-03`).
- [x] Extend `L1a` tooling tests in AD-17 (`AD-17`).

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Targets | Justification |
| :--- | :--- | :--- | :--- |
| L1a | Extend | `tests/unit/tooling/test_agent_finops_audit.py`, `tests/unit/tooling/test_preflight_and_governance_lint.py` | Cliff taxonomy, anomalies, governance & skill lints |
| L1b | N/A | none | Rules & Python tooling only |
| L2 | N/A | none | Rules & Python tooling only |
| L3 | N/A | none | Rules & Python tooling only |
| L4 | N/A | none | Rules & Python tooling only |
| Security | N/A | none | Rules & Python tooling only |
| L5 | N/A | none | Rules & Python tooling only |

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
| `ruff-check` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 1.04 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/mypy --strict apps/api apps/worker packages/orcia-connectors…` |
| `lint-tests` | `PASS` | 0 | 11.89 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 16.17 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_i18n_backend_catalog_and_eng…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.26 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m pytest tests/unit/test_integration_no_manual_app_st…` |
| `lint-imports` | `PASS` | 0 | 0.62 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.13 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_test_fixture_index.py --check` |
| `openapi-check` | `PASS` | 0 | 12.88 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` |
| `coverage-gate` | `PASS` | 0 | 0.33 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python scripts/agent_check_lib/coverage_gate.py --xml /home/r…` |
| `diff-cover` | `PASS` | 0 | 0.41 | `/home/romain/Documents/Projects/ORCIA/.venv/bin/python -m diff_cover.diff_cover_tool /home/romain/Documents/P…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `8,215,059` / `1,862,148` |
| Weighted Cost / Pro Share | `2,813,187.00` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `85.6%` / `4.8%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `116ef993-fbb7-437f-af9c-16fc0f8f1b41, 19d93902-1e57-4150-ba3b-29a329df920a, 28003f81-d621-44a0-8726-d05180a4670a, a73f4f13-4a20-4136-b127-c…` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 22 | 1,566,615 | 85.8% | 46,356 | 541,917.90 | 19.3% |
| `gemini-4-neon-high` | 32 | 2,123,896 | 87.0% | 58,409 | 1,040,688.00 | 37.0% |
| `gemini-helium-high` | 52 | 4,524,548 | 84.8% | 39,721 | 1,230,581.10 | 43.7% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 11 | 1,050,407 |
| `other_tool` | 11 | 1,064,704 |
| `read_docs` | 2 | 41,061 |
| `read_src` | 26 | 1,658,745 |
| `read_test` | 11 | 669,685 |
| `run_test_or_check` | 11 | 962,607 |
| `shell_explore` | 22 | 1,649,016 |
| `write_docs` | 3 | 281,450 |
| `write_src` | 6 | 607,528 |
| `write_test` | 3 | 229,856 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
`T-D3` `review: "quick"` (`edge-case-hunter` + `verification-gap`, `flash`) on `diff-46d354dc4e8a.diff` + `diff-46d354dc4e8a-signatures.md`:

- **Accepted & Fixed (`scripts/agent_check_lib/token_parser.py`, converged by both lenses):** Track `last_exit_plan_turn` in `analyze_transcript` and require `since_epm is None or since_epm > 2` before incrementing `async_task_wakeup_cliff_count`, matching `_classify_cliff_trigger`'s `post_exit_plan_mode_prefix` precedence (`354` L `<= 400` L).
- **Accepted & Fixed (`tests/unit/tooling/test_agent_finops_audit.py`, `verification-gap`):** Added assertions covering (1) `post_exit_plan_mode_prefix` vs `async_task_wakeup_cold_miss` precedence in both `analyze_transcript` and `analyze_transcript_forensics`, (2) `async_task_wakeup_cold_miss` anomaly emission, ordering after `other_cold_miss`, and Markdown rendering, and (3) multi-conversation `conv_id` sorting and per-`(conv_id, model)` `unrecognized_model` deduplication.
- **Dismissed:** None.
- **Post-fix Verification:** `pytest` (`19/19` PASS), `check_agent_rules.py` (`AGENTS.md=3886 B <= 4096 B`, PASS), `lint_agent_governance.py` (`0 drift`, PASS); `fmt-fix` wrapped line 290 E501 cleanly.
