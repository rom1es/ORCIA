---
date: 2026-12-10
story: "story-guardrails-search-and-scope-archive-exclusions"
domain: "Tooling & Guardrails (chore)"
summary: "Exclude cold archive directories across diff staging, repository search, transcript R-READ-02 telemetry, scout packs, and story preflight scope checks."
status: built
route: dispatch
baseline_commit: "21a2aa50e8031ca20863d043308f1c168f9b078b" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-guardrails-search-and-scope-archive-exclusions — Guardrails, Search, and Scope Archive Exclusions

- **Date**: 2026-12-10
- **Story / Sprint Key**: `story-guardrails-search-and-scope-archive-exclusions`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`
- **Author / Context**: Exclude cold archive directories across diff staging, repository search, transcript R-READ-02 telemetry, scout packs, and story preflight scope checks. | Risk: Standard (`low`)
- **Associated Commits**: `73a0fb92`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`low`)
**Traces:** REQ-01, REQ-02, REQ-03, INV-1, INV-4, OKR-1, OKR-3

**Problem:** Cold archive trees (`docs/implementation-artifacts/archive-v6/` and `docs/implementation-artifacts/bmad/archive/`) are not yet excluded from diff staging, repository search, `R-READ-02` transcript telemetry, preflight scope counting, or scout-pack target resolution. Bulk moves in Stories 2–4 would pollute diffs, searches, and scope gates without these guards.

**Approach:** Add the two archive directory patterns to `_bmad/custom/eng-guardrails.toml` and `.rgignore`, flag `archive-v6/` full-reads in `token_parser.py`, and filter `cfg.diff_excludes` paths via a shared helper in `guardrails_config.py` consumed by `preflight_story_scope.py` and `scout_pack.py`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-10T18:58:53Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/tickets/story-guardrails-search-and-scope-archive-exclusions.md`
- **Story ID**: `story-guardrails-search-and-scope-archive-exclusions`
- **Targets**: `5` | **Query tokens**: `and, archive, exclusions, guardrails, req, scope, search`
- **Scope Ceiling**: `5/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `.rgignore` (`17` L, compact): *(no top-level exported symbols)*
- `_bmad/custom/eng-guardrails.toml` (`32` L, compact): *(no top-level exported symbols)*
- `scripts/agent_check_lib/token_parser.py` (`392` L, bounded-read required (>200 L)): class `ConversationStats` (L71-L97), def `_conv_id_from_path` (L100-L109), def `_read_head_lines` (L112-L114), def `_extract_parent_from_head` (L117-L134), def `_is_test_path` (L137-L141), def `_is_docs_path` (L144-L149), def `extract_tokens` (L152-L168), def `_parse_calls_field` (L171-L184), def `extract_tool_calls` (L187-L205), def `_read_path_and_range` (L208-L216), def `_is_dup_read` (L219-L233), def `_classify_call` (L236-L250), def `_is_llm_turn_record` (L253-L256), def `analyze_transcript` (L259-L331), def `_canonical_transcripts` (L334-L344), def `_matches` (L347-L359), def `discover_transcript_files` (L362-L392)
- `scripts/preflight_story_scope.py` (`229` L, bounded-read required (>200 L)): def `expand_braces` (L55-L74), def `_normalize_candidate` (L77-L94), def `extract_story_paths` (L97-L117), def `load_impact_json` (L120-L140), def `_verdict` (L143-L144), def `evaluate_story_scope` (L147-L191), def `main` (L194-L225)
- `scripts/scout_pack.py` (`395` L, bounded-read required (>200 L)): def `_fold` (L40-L42), def `_tokenize` (L45-L57), def `_extract_py_symbols` (L60-L80), def `_extract_ts_symbols` (L83-L92), def `_has_parametrize` (L95-L102), def `_inspect_py_test` (L105-L127), def `_match_markdown_table` (L130-L142), def `_find_query_tests` (L145-L177), def `_rank_tests` (L180-L188), def `build_scout_pack` (L191-L327), def `main` (L330-L391)

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via query-match)*
##### Unit (`tests/unit/`)
- `tests/unit/tooling/test_agent_search_and_bounded_exec.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py` [canonical] *(via reverse_import:scripts.agent_check, reverse_import:scripts.scout_pack)*
- `tests/unit/tooling/test_agent_token_report_catalog_and_output.py` [canonical; parametrize: `test_classify_model_tier_variants_and_unknown_handling`:L173] *(via reverse_import:scripts.agent_check_lib.token_parser, reverse_import:scripts.agent_token_report)*
- `tests/unit/tooling/test_bmod_eng_guardrails.py` [canonical] *(via reverse_import:scripts.preflight_story_scope)*
- `tests/unit/tooling/test_preflight_and_governance_lint.py` [canonical; parametrize: `test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml`:L268] *(via reverse_import:scripts.agent_check, reverse_import:scripts.preflight_story_scope)*
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` [canonical; parametrize: `test_bmad_custom_overrides_pass_schema_check`:L278, `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults`:L286, `test_bmad_build_stateless_fixer_precedence_and_worker_hygiene`:L347, `test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails`:L372] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_check_stages.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_token_report.py` [canonical; parametrize: `test_token_parser_classifies_agent_check_subcommands_and_governance_scripts`:L277, `test_token_parser_counts_r_read_02_full_reads`:L295, `test_token_report_story_scan_checks_50_lines_and_normalizes_separators`:L307] *(via reverse_import:scripts.agent_check_lib.token_parser, reverse_import:scripts.agent_token_report)*
- *(+7 more)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_story_23_5_search_scope_and_cache_postgres18.py` [legacy-story-file; shared-topology] *(via query-match)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/10-command-palette-search.spec.ts` *(query-match)*
- `apps/web/src/__tests__/scope-switcher-and-org-sync.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-20-1-mon-organisation-and-scoped-activity.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-25-2-shell-9-items-org-admin-and-unified-scope.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-28-3-scoped-sources-deliverables-and-members-tabs.test.tsx` *(query-match)*
- `apps/web/src/__tests__/story-29-1-processes-and-finops-scope.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-030` | Sandbox hors processus bimodale (wasmtime T1 / conteneur T2) et gates… | feature | live | runtime | UJ-6 | 1 |
| `CAP-083` | Atelier orcia-pack-builder (processus 1-5, generate-and-attach, valid… | feature | live | runtime | UJ-10, UJ-19 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/orgUnitsScopeHelpers.ts` | Vitest setup/mock helper module. | `computeOrgSubtreeAndAncestors`, `countAttachedWorkspacesForUnit`, `getAllMockKnownOrgUsers`, `hydrateMockOrgUnitsFromSetup`, `isMockUserKnown`, `resolveMockOrgActor`, `syncSetupOrgUnitsFromMock` |
| `tests/integration/_shared_topology_fixture.py` | Session-scoped PG18/Redis/SeaweedFS topology and `flock` template cloning helpers. | `SharedIntegrationTopology`, `clone_worker_database_from_template()`, `open_shared_integration_topology()`, `prepare_dbos_template_database()`, `prepare_pg18_template_database()`, `resolve_template_clone_lock_path()`, `resolve_worker_identity()`, `run_alembic_upgrade_head()`, `run_dbos_schema_migrations()` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |

**Always:** `INV-1` (Zero CI and Governance Regression: all static/unit gates pass with zero broken references); `INV-4` (Bounded Story Sizing and Staged Hygiene: keep lot within ceiling and leave unrelated staged UX deletions untouched); preserve existing `diff_excludes` behavior on source/test files and `PLANNING_ARTIFACT_EXCLUDES` opt-out (`--include-planning-artifacts`); keep all modified files `<= 400` lines (`R-CORE-11`) and Python 3.12 compatible.

**Never:** Relocate architecture files or rewrite active paths (Story `2`); move/archive v6 artifacts, retire `sprint-status.yaml`, or archive closed v7 epics (Story `3`); split TLRs or edit `sync_site_catalog.py` (Story `4`); touch `scripts/agent_search.py` `BUILTIN_EXCLUDES` unnecessarily; track gitignored `_bmad/custom/config.user.toml`; push to remote.

### 1.3 Acceptance Criteria
- REQ-01: WHEN `agent_check.py stage-diff` or `agent_search.py` runs, tracked/untracked files under `docs/implementation-artifacts/archive-v6/` and `docs/implementation-artifacts/bmad/archive/` shall be excluded while active files and `--include-planning-artifacts` opt-out remain intact.
- REQ-02: WHEN `token_parser.py` parses an unbounded `read_file` targeting any `archive-v6/` path, `r_read_02_full_read_count` shall increment while `generated_full_read_count` remains unchanged.
- REQ-03: WHEN `preflight_story_scope.py` or `scout_pack.py` receives paths matching `cfg.diff_excludes`, those paths shall be excluded from `estimated_files`, `missing_paths`, and scout targets.
- INV-1 / INV-4: WHEN `scripts/agent_check.py static` and targeted tooling pytest suites run after edits, all checks shall exit `0` with zero unrelated file changes.

- **Ticket `verify`**: Unit tests confirm stage-diff, agent_search.py, token_parser.py, scout_pack.py, and preflight_story_scope.py deterministically ignore archive-v6/ and bmad/archive/ paths.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-01 | `stage-diff` skips archive files | Tracked & untracked files in `docs/implementation-artifacts/archive-v6/` and `bmad/archive/` | Both omitted from staged diff even with `--include-planning-artifacts`; source changes kept | No error expected |
| REQ-01 | `agent_search.py` skips archive dirs | Repo `.rgignore` loaded; matching token in `archive-v6/` and `bmad/archive/` + active file | Only active file hits returned; direct `--path` into either archive dir returns `[]` | No error expected |
| REQ-02 | `R-READ-02` flags `archive-v6/` full-read | Unbounded `read_file` on `docs/implementation-artifacts/archive-v6/...` or `tech-lead-reports/archive-v6/...` | `r_read_02_full_read_count` increments by 1; `generated_full_read_count` stays `0`; bounded reads unaffected | No error expected |
| REQ-03 | Preflight filters excluded archive paths | Story markdown or `--impact-files`/`--impact-json` citing `docs/implementation-artifacts/archive-v6/...` or `bmad/archive/...` | Excluded paths omitted from `estimated_files` and `missing_paths`; non-excluded missing paths still fail | Non-excluded missing/oversize still exit `1` |
| REQ-03 | Scout pack filters excluded targets | `--story` or `--targets` listing active files plus excluded archive paths | Archive paths omitted from Markdown `Targets` count, symbol list, and CLI `target(s)` count | Invalid/missing `--story` still exits `2` |
| INV-1 | Prefix-collision safety | Path `docs/implementation-artifacts/archive-v60/doc.md` vs exclude `docs/implementation-artifacts/archive-v6/**` | Not excluded (segment boundary enforced) | No error expected |

- **Shared matcher in `guardrails_config.py`**: Both `preflight_story_scope.py` and `scout_pack.py` already import `load_guardrails_config`, and `guardrails_config.py` importing `normalize_rel_posix_path` from `scripts.agent_check_lib.changes` (stdlib-only) introduces no cycle. Placing `is_diff_excluded` there keeps `scout_pack.py` (`395` L) under the `400` L ceiling.
- **Python 3.12 compatibility**: Environment runs Python `3.12.3` (`PurePosixPath.full_match` does not exist). Match trailing `/**`, `/*`, and `/` by stripping the suffix to `prefix` and checking `norm.rstrip("/") == prefix or norm.startswith(f"{prefix}/")`; fall back to exact match, directory prefix, or `fnmatch.fnmatchcase(norm, pat)`.
- **Line-ceiling discipline on near-400 L test files**: Extend `test_agent_token_report.py` (`393` L) by adding 2 parametrize tuples to `test_token_parser_counts_r_read_02_full_reads` (`395` L). Extend `test_stage_diff_and_bmad_overrides.py` (`397` L) compactly inside `_seed_stage_diff_repo` + real config check (or trim redundant blank lines) to stay `<= 400` L.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `_bmad/custom/eng-guardrails.toml` -- append `"docs/implementation-artifacts/archive-v6/**"` and `"docs/implementation-artifacts/bmad/archive/**"` to `diff_excludes` -- satisfies REQ-01 for `stage-diff` and downstream guardrails consumers.
- [x] `.rgignore` -- append `docs/implementation-artifacts/archive-v6/` and `docs/implementation-artifacts/bmad/archive/` -- satisfies REQ-01 for `agent_search.py` and ripgrep without touching `BUILTIN_EXCLUDES`.
- [x] `scripts/agent_check_lib/token_parser.py` -- add `archive-v6/|` to `R_READ_02_PATH_RE` (L32-L38) -- satisfies REQ-02 for root and nested (`tech-lead-reports/archive-v6/`) full-read telemetry.
- [x] `scripts/agent_check_lib/guardrails_config.py` -- add `is_diff_excluded(path: str, excludes: Iterable[str]) -> bool` using `normalize_rel_posix_path` and `fnmatch.fnmatchcase` (Python 3.12 safe) with segment-safe `/**`, `/*`, `/` prefix handling -- shared DRY matcher for REQ-03.
- [x] `scripts/preflight_story_scope.py` -- filter `spec_paths`, `required`, and merged `impact_json`/`impact_files` through `is_diff_excluded(..., cfg.diff_excludes)` in `evaluate_story_scope()` -- satisfies REQ-03 scope counting and existence checks.
- [x] `scripts/scout_pack.py` -- filter `targets` through `is_diff_excluded(..., cfg.diff_excludes)` in both `build_scout_pack()` and `main()` (before computing `len(targets)` in CLI output) -- satisfies REQ-03 target filtering.
- [x] `tests/unit/tooling/{test_stage_diff_and_bmad_overrides,test_agent_search,test_agent_token_report,test_preflight_and_governance_lint,test_scout_pack}.py` -- extend canonical matrices for all I/O Matrix rows and prefix-collision safety while keeping every file `<= 400` L -- proves REQ-01..03 and INV-1.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/tooling/{test_stage_diff_and_bmad_overrides,test_agent_search,test_agent_token_report,test_preflight_and_governance_lint,test_scout_pack}.py` | Covers REQ-01 (`stage-diff` + `.rgignore`/`agent_search`), REQ-02 (`R_READ_02_PATH_RE`), REQ-03 (`preflight_story_scope` + `scout_pack` + `is_diff_excluded` prefix/suffix boundaries); zero new test files; `diff-cover >= 80%`. |
| **L1b — TS/Vitest** | N/A | — | N/A: dev tooling and guardrails config only; no TypeScript/frontend code touched. |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no database, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector schema changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: deterministic tooling behavior verified in L1a unit tests. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, SSRF, or runtime security boundary changes. |
| **L5 — Playwright E2E** | N/A | — | N/A: no web UI or E2E spec changes. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `.rgignore` | Modified | `+2 / -0` |
| `_bmad/custom/eng-guardrails.toml` | Modified | `+2 / -0` |
| `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/tickets/story-guardrails-search-and-scope-archive-exclusions-plan.md` | Created | `+116 / -0` |
| `scripts/agent_check_lib/guardrails_config.py` | Modified | `+33 / -1` |
| `scripts/agent_check_lib/token_parser.py` | Modified | `+1 / -1` |
| `scripts/preflight_story_scope.py` | Modified | `+17 / -8` |
| `scripts/scout_pack.py` | Modified | `+10 / -8` |
| `tests/unit/tooling/test_agent_search.py` | Modified | `+39 / -0` |
| `tests/unit/tooling/test_agent_token_report.py` | Modified | `+13 / -7` |
| `tests/unit/tooling/test_preflight_and_governance_lint.py` | Modified | `+76 / -0` |
| `tests/unit/tooling/test_scout_pack.py` | Modified | `+59 / -0` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` | Modified | `+58 / -58` |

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
tests/unit/tooling/test_agent_search.py            |  39 +++++++
 tests/unit/tooling/test_agent_token_report.py      |  20 ++--
 .../tooling/test_preflight_and_governance_lint.py  |  76 ++++++++++++++
 tests/unit/tooling/test_scout_pack.py              |  59 +++++++++++
 .../tooling/test_stage_diff_and_bmad_overrides.py  | 116 ++++++++++-----------
 5 files changed, 245 insertions(+), 65 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 2.99 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/mypy --strict apps/api apps/worker packages/orci…` |
| `lint-tests` | `PASS` | 0 | 9.04 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.56 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python -m pytest tests/unit/test_i18n_backend_ca…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.20 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python -m pytest tests/unit/test_integration_no_…` |
| `lint-imports` | `PASS` | 0 | 0.55 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/lint_spine.py --workspace docs/pl…` |
| `rules-lint` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.80 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.19 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/generate_test_fixture_index.py --…` |
| `openapi-check` | `PASS` | 0 | 15.10 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.20 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/generate_vitest_openapi_mocks.py…` |
| `coverage-gate` | `PASS` | 0 | 0.36 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/agent_check_lib/coverage_gate.py…` |
| `diff-cover` | `PASS` | 0 | 0.49 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python -m diff_cover.diff_cover_tool /home/romai…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `24,681,974` / `4,690,221` |
| Weighted Cost / Pro Share | `8,471,695.50` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `77.9%` / `18.8%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `10c29f2c-f3ae-4cf5-ab85-39bdba746825, 19395c47-6565-4664-a920-c33e4310b940, 214a9741-6af0-4148-a865-0dd32bb2f496, 5e7995e7-0197-4ad4-a429-3…` |
| Always-On Rule Bytes | `AGENTS.md=3843 B`, `always-on=3854 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 109 | 19,654,226 | 76.3% | 48,278 | 6,342,872.20 | 74.9% |
| `gemini-4-hydrogen-tiered-high` | 65 | 3,064,469 | 87.4% | 89,754 | 1,012,966.40 | 12.0% |
| `gemini-4-neon-high` | 22 | 1,963,279 | 78.2% | 40,814 | 1,115,856.90 | 13.2% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 37 | 5,340,010 |
| `other_tool` | 19 | 2,428,478 |
| `poll_task` | 3 | 526,211 |
| `read_docs` | 11 | 1,666,908 |
| `read_src` | 52 | 4,798,159 |
| `read_test` | 12 | 770,368 |
| `run_test_or_check` | 24 | 3,706,978 |
| `shell_explore` | 22 | 3,296,933 |
| `write_docs` | 9 | 1,583,632 |
| `write_src` | 4 | 351,422 |
| `write_test` | 3 | 212,875 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Pass 1 (`quick`, `flash`)**: `0` high / `0` medium / `1` low / `1` false / `0` maybe-false:
  - `low` (`patch`): `scripts/agent_check_lib/guardrails_config.py` chained `.removesuffix("/**").removesuffix("/*")` strips both suffixes on `/*/**` patterns (e.g., `docs/*/**` → `docs`). Fix with single-suffix slice (`pat[:-3]` / `pat[:-2]` / `pat`) + unit test assertions.
  - `false` (`rejected`): bare directory match `fnmatchcase(norm, prefix)` for glob `/*` patterns (e.g., `packages/ui/dist` against `packages/*/dist/*`) is intentional parity with non-glob directory exclusion (`norm == prefix`).
