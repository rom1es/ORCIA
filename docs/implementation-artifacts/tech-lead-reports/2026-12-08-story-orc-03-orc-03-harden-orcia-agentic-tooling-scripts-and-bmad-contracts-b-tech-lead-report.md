---
date: 2026-12-08
story: "orc-03"
domain: "chore"
summary: "Implement a 2-wave, 6-micro-lot hardening pass across scripts/ and _bmad/custom/: add 0-token --story scouting in scout_pack.py and --regex hint in agent_search.py (Lot 1a); add --batch manifest exec…"
status: built
route: dispatch
baseline_commit: "a40a69159b2fd1798f9f4de68a6ffdd26d2a0ddc" # pragma: allowlist secret
review_loop_iteration: 0
---

# orc-03 — ORC-03: Harden ORCIA agentic tooling (scripts/) and BMAD contracts (_bmad/custom/)

- **Date**: 2026-12-08
- **Story / Sprint Key**: `orc-03`
- **Capability(ies)**: `REQ-09`, `REQ-10`, `REQ-11`, `REQ-12`, `REQ-13`
- **Author / Context**: Implement a 2-wave, 6-micro-lot hardening pass across scripts/ and _bmad/custom/: add 0-token --story scouting in scout_pack.py and --regex hint in agent_search.py (Lot 1a); add --batch manifest execution and exit-2 validation guards in run_mutmut_gate.py (Lot 1b); add stateful disk-backed fixer-guard cap enforcement in agent_check.py and gate_runner.py (Lot 2a); automate mutmut table and triage fallback in generate_story_tlr.py (Lot 2b); align worker contracts in _bmad/custom/rules.toml and GOVERNANCE-SSOT.md (Lot 3); enforce Q-08 wave rotation, KV-cache hygiene, hard fixer-guard HALT, and CLI drift regression testing (Lot 4). | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-09..REQ-13, INV-1, INV-3, INV-6, OKR-1..OKR-5

**Problem:** Multi-lot runs still rely on prompt-only rules for fixer caps, manual `scout_pack.py` target wiring, per-target `mutmut` parent wakeups, and manual TLR `mutmut`/triage edits, while `_bmad/custom/` lacks `Q-08` wave partitioning and CLI drift tests.

**Approach:** Execute a 2-wave (`Q-08`), 6-micro-lot (`<= 6` files/lot, `<= 400 L`/file) hardening pass: Wave A (`Lots 1a, 1b, 2a, 2b`) delivers deterministic Python CLI tooling + unit tests, followed by a clean `Q-08` session stop; Wave B (`Lots 3, 4`) aligns `_bmad/custom/` + `GOVERNANCE-SSOT.md` and adds a CLI-to-prompt drift regression test.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Targets**: `8` | **Query tokens**: `bmad, fixer, mutmut, scout, tlr`
- **Scope Ceiling**: `8/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `scripts/agent_check.py` (`269` L, bounded-read required (>200 L)): def `_build_parser` (L31-L120), def `_load_worker_finish` (L123-L130), def `_dispatch_subcommand` (L133-L173), def `main` (L176-L265)
- `scripts/agent_check_lib/_mutmut_ephemeral.py` (`190` L, compact): def `normalize_only_mutate` (L24-L37), def `load_pkg_mutmut_config` (L40-L49), def `stage_ephemeral_workspace` (L52-L129), def `load_baseline_survivors` (L132-L166), def `write_survivors_report` (L169-L190)
- `scripts/agent_check_lib/gate_runner.py` (`393` L, bounded-read required (>200 L)): class `GateCheckSpec` (L48-L54), class `GateCheckResult` (L58-L72), class `GateVerdict` (L76-L90), def `write_verdict_json` (L93-L107), def `extract_worker_claim_passed` (L110-L121), def `_has_changed_python_sources` (L124-L128), def `_resolve_gate_mypy_targets` (L131-L149), def `_resolve_pre_merge_coverage_inputs` (L152-L170), def `_build_gate_plan_impl` (L173-L241), def `build_gate_plan` (L244-L266), def `_run_subprocess_with_timeout` (L269-L289), def `_format_excerpt` (L292-L298), def `_execute_spec` (L301-L331), def `run_deterministic_gates` (L334-L393)
- `scripts/agent_check_lib/mutmut_gate.py` (`326` L, bounded-read required (>200 L)): class `MutmutSummary` (L35-L75), def `parse_mutmut_entries` (L78-L87), def `parse_mutmut_results` (L90-L99), def `extract_mutmut_survivors` (L102-L104), def `evaluate_mutmut_gate` (L107-L120), def `_default_run_cmd` (L123-L124), def `_cleanup_mutants_dir` (L127-L130), def `_resolve_optional_path` (L133-L136), def `run_mutmut_gate` (L139-L257), def `main` (L260-L326)
- `scripts/agent_search.py` (`204` L, bounded-read required (>200 L)): def `load_ignore_patterns` (L51-L60), def `_is_excluded` (L63-L87), def `_rel_posix` (L90-L94), def `search_repo` (L97-L158), def `main` (L161-L200)
- `scripts/generate_story_tlr.py` (`176` L, compact): def `_resolve_path` (L36-L37), def `build_tlr_from_args` (L40-L115), def `_parse_args` (L118-L144), def `main` (L147-L172)
- `scripts/scout_pack.py` (`369` L, bounded-read required (>200 L)): def `_fold` (L35-L37), def `_tokenize` (L40-L52), def `_extract_py_symbols` (L55-L75), def `_extract_ts_symbols` (L78-L87), def `_has_parametrize` (L90-L97), def `_inspect_py_test` (L100-L122), def `_match_markdown_table` (L125-L137), def `_find_query_tests` (L140-L172), def `_rank_tests` (L175-L183), def `build_scout_pack` (L186-L308), def `main` (L311-L365)
- `scripts/tlr_generator_lib/renderer.py` (`379` L, bounded-read required (>200 L)): class `TlrInputs` (L24-L37), def `_slugify` (L40-L42), def `derive_tlr_filename` (L45-L64), def `_sanitize_cell` (L67-L71), def `_format_gate_metrics` (L74-L112), def `_format_verification_commands` (L115-L148), def `_format_token_kpis` (L151-L234), def `render_tlr_markdown` (L237-L379)

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/tooling/test_generate_story_tlr.py` [canonical; parametrize: `test_generate_story_tlr_fails_closed`:L251] *(via reverse_import:scripts.generate_story_tlr, reverse_import:scripts.tlr_generator_lib)*
- `tests/unit/tooling/test_mutmut_gate.py` [canonical] *(via reverse_import:scripts.agent_check_lib.mutmut_gate)*
- `tests/unit/tooling/test_scout_pack.py` [canonical; parametrize: `test_match_tier1_domain_normalizes_slashes_and_dot_prefix`:L30, `test_build_scout_pack_tags_tier1_modules_from_ssot`:L62, `test_normalize_rel_posix_path_preserves_leading_dots_and_bare_dot`:L96] *(via reverse_import:scripts.agent_check_lib.playwright_shards, reverse_import:scripts.scout_pack)*
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` [canonical; parametrize: `test_bmad_custom_overrides_pass_schema_check`:L278, `test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults`:L286, `test_bmad_build_stateless_fixer_precedence_and_worker_hygiene`:L347, `test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails`:L372] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_bmad_tickets_layout.py` [canonical] *(via query-match)*
- `tests/unit/tooling/test_generate_tlr_index.py` [canonical] *(via query-match)*
- `tests/unit/tooling/test_agent_check_stages.py` [canonical] *(via reverse_import:scripts.agent_check)*
- `tests/unit/tooling/test_agent_search.py` [canonical] *(via reverse_import:scripts.agent_search)*
- *(+9 more)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
- *(no capability rows matched query tokens)*

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
- *(no fixture rows matched query tokens)*

**Always:** `INV-1` (`AGENTS.md <= 4,096 B`, `lint_agent_governance.py` `0` drift), `INV-6` (`<= 6` files/lot), `R-CORE-11` (`<= 400 L` per file via helper extraction), `R-CORE-01` (`.venv/bin/*`), `R-CORE-12` (no `&&`, no `grep`/`rg`), `R-ROUTE-01` (Parent delegates code/test edits to `bmad-dev-worker`).

**Never:** Exceed `400 L` on any file; run `run_mutmut_gate.py` inside `bmad-dev-worker`; double-count `fixer_calls` in `fixer-guard`; modify unrelated untracked OPT-13 docs.

### 1.3 Acceptance Criteria
- REQ-09: WHEN `scout_pack.py --story <path>` runs, it resolves targets/queries at 0 tokens, writes `.agent_check/tmp/scout_pack-<story_id>.md` with a freshness header, and exits `2` on missing/empty targets; `agent_search.py` supports `--regex` and emits a canonical example on `argparse` error.
- REQ-10: WHEN `run_mutmut_gate.py --batch <manifest.json>` runs, it executes all targets in one invocation, continues on mutation failure (`exit 1`), always writes `.agent_check/tmp/mutmut-results-<story_id>.json` and Markdown summary, and exits `2` on empty `only_mutate`/`test_selection` or baseline metadata mismatch/omission.
- REQ-11: WHEN `agent_check.py fixer-guard --story <id>` runs, it enforces `fixer_calls < 3` and `consecutive_failures < 2` on disk without double-counting dispatch vs outcome, requires `--operator-ack` to reset, and causes `gate --profile post-worker --story-id <id>` to fail on breach.
- REQ-12: WHEN `generate_story_tlr.py` runs with `--mutmut-results` and optional `--story`, it deterministically renders the `§3` `mutmut` table, triage JSON fallback, auto-resolved `scout_pack-<story_id>.md`, and `status: built` fallback.
- REQ-13: WHEN Wave B contracts and `test_bmad_cli_drift.py` run, every CLI flag referenced in `_bmad/custom/*.toml` matches `--help` and `lint_agent_governance.py` passes cleanly.

- **Ticket `verify`**: .venv/bin/ruff check, .venv/bin/mypy --strict, targeted .venv/bin/pytest --no-cov -q, .venv/bin/python scripts/agent_check.py gate --profile post-worker, .venv/bin/python scripts/lint_agent_governance.py, and .venv/bin/python scripts/check_agent_rules.py exit 0.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Case | Input | Expected Output | On Violation |
|---|---|---|---|---|
| REQ-09 | `scout_pack.py --story` | Story w/ or w/o frontmatter; missing path; empty targets | Writes `.agent_check/tmp/scout_pack-<story_id>.md` + freshness header; `exit 2` if missing/empty | `test_scout_pack.py` fails |
| REQ-09 | `agent_search.py` | `--regex`, conflict, or bad CLI args | `--regex` matches `--pattern`; `argparse` error prints canonical example | `test_agent_search.py` fails |
| REQ-10 | `run_mutmut_gate.py --batch` | Manifest JSON w/ mixed pass/fail or invalid inputs | Continues all targets on mutation fail (`exit 1`), always writes JSON + MD; `exit 2` on empty/mismatch | `test_mutmut_batch.py` fails |
| REQ-11 | `agent_check.py fixer-guard` | `--check`, `--record-dispatch`, `--record-outcome`, `--reset` | `exit 2` (`HALT_OPERATOR_REQUIRED`) at `calls>=3` or `failures>=2`; no double-count; `gate` fails on breach | `test_fixer_guard.py` fails |
| REQ-12 | `generate_story_tlr.py` | `--mutmut-results`, `--story`, `--plan`, `triage-<id>.json` | Renders `§3` `mutmut` table, triage fallback, auto-resolves `scout_pack-<id>.md`, defaults `status: built` | `test_tlr_mutmut_and_triage.py` fails |
| REQ-13 | `_bmad/custom/` & drift test | Wave B contracts & `test_bmad_cli_drift.py` | Every referenced `scripts/*.py` subcommand/flag exists in `--help`; `lint_agent_governance.py` passes | `test_bmad_cli_drift.py` fails |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/scout_story.py` (new) -- Parse story frontmatter (`story_id`/`context`/`depends_on`/`covers`) and `## Target Files` / `## Scope` paths, derive `<story_id>`, and raise `ScoutStoryError` (`exit 2`) on missing file or zero targets.
- [x] `scripts/scout_pack.py` -- Add `--story <path>`, default `.agent_check/tmp/scout_pack-<story_id>.md` when `--story` is passed, emit freshness metadata header, and exit `2` with hint on `ScoutStoryError`.
- [x] `tests/unit/tooling/test_scout_pack.py` -- Test valid frontmatter story, no-frontmatter story, missing path (`exit 2`), empty targets (`exit 2`), and default output paths.
- [x] `scripts/agent_search.py` -- Add `--regex` alias for `--pattern` and emit a single-line canonical usage example on `argparse` error.
- [x] `tests/unit/tooling/test_agent_search.py` -- Test `--regex` alias, conflict handling, and usage example on CLI error.
- [x] `scripts/agent_check_lib/_mutmut_ephemeral.py` -- Add `MutmutValidationError` and fail closed on empty `only_mutate`/`test_selection` and missing or mismatched baseline `package`/`only_mutate`.
- [x] `scripts/agent_check_lib/mutmut_batch.py` (new) -- Load/validate `--batch <manifest.json>`, run all targets sequentially (continuing remaining targets on mutation/test failure `exit 1`), write `.agent_check/tmp/mutmut-results-<story_id>.json`, and print consolidated Markdown table.
- [x] `scripts/agent_check_lib/mutmut_gate.py` -- Refactor reusable `execute_mutmut_gate`, make `--package` / `--batch` mutually exclusive, add `--story-id` / `--results-out`, and exit `2` on `MutmutValidationError`.
- [x] `tests/unit/tooling/test_mutmut_batch.py` (new) -- Test batch execution, partial-failure continuation (`exit 1` + full report), JSON schema, and all 3 `exit 2` validation guards.
- [x] `tests/unit/tooling/test_mutmut_gate.py` -- Update validation exit-code assertions (`1` -> `2`) only if tightened guards break existing checks (`<= 400 L`).
- [x] `scripts/agent_check_lib/fixer_guard.py` (new) -- Atomic `.agent_check/state/<story_id>.json` state (`max_fixer_calls=3`, `max_consecutive_failures=2`), `--check` (`exit 2` + `HALT_OPERATOR_REQUIRED`), `--record-dispatch` (`fixer_calls += 1`), `--record-outcome --success|--failure` (`consecutive_failures` only), `--reset --operator-ack`.
- [x] `scripts/agent_check.py` -- Register `fixer-guard` subcommand and `--story-id` on `gate`.
- [x] `scripts/agent_check_lib/gate_runner.py` -- Add `fixer_guard` field to `GateVerdict`, evaluate `story_id` on `post-worker`/`post-fixer`, and fail the gate on cap breach (`<= 400 L`).
- [x] `tests/unit/tooling/test_fixer_guard.py` (new) -- Test cap boundaries, zero double-counting between dispatch/outcome, `--reset --operator-ack`, and `gate --profile post-worker --story-id` breach failure.
- [x] `scripts/tlr_generator_lib/mutmut_render.py` (new) -- Load `--mutmut-results` JSON, render `§3` `mutmut` Markdown table, load `.agent_check/tmp/triage-<story_id>.json` fallback, and resolve `.agent_check/tmp/scout_pack-<story_id>.md` when `--story` is given.
- [x] `scripts/generate_story_tlr.py` -- Add `--story`, `--mutmut-results`, `--triage-json`, and auto-resolve `.agent_check/tmp/scout_pack-<story_id>.md` (with explicit `--scout-pack` override).
- [x] `scripts/tlr_generator_lib/renderer.py` -- Render `mutmut` table in `§3.2`, triage fallback in `§3.5`, and change default status fallback from `"done"` to `"built"` (`<= 400 L`).
- [x] `scripts/tlr_generator_lib/__init__.py` -- Export `mutmut_render` helpers.
- [x] `tests/unit/tooling/test_tlr_mutmut_and_triage.py` (new) -- Verify deterministic `mutmut` table, triage fallback, `--story` scout-pack resolution + override, `status: built` default, and `check_implementation_docs.py` compliance.
- [x] `_bmad/custom/rules.toml` -- Require worker `ruff check`, `mypy --strict`, targeted `pytest`; forbid worker `run_mutmut_gate.py`; reinforce `R-CORE-12`; require `scout_pack.py --story` precondition + `<= 10` tool calls on `bmad-scout`; keep stateless `bmad-fixer-worker` scope.
- [x] `docs/agent-playbooks/GOVERNANCE-SSOT.md` -- Sync concise cross-references for worker `mypy --strict`, no-`mutmut`, `scout_pack.py --story`, `fixer-guard`, and `run_mutmut_gate.py --batch`.
- [x] `_bmad/custom/rules.toml` -- Enforce `fixer-guard --story <id> --check` before `bmad-fixer-worker` (`exit 2` -> immediate operator `HALT`) and forbid parent shell fan-out (`run_mutmut_gate.py --batch` / single multi-path `pytest`).
- [x] `_bmad/custom/bmad-build.toml` -- Add `Q-08` wave partitioning (`> 3` lots or `> 25` files), Checkpoint 1 artifact-write hygiene, and `on_complete` `generate_story_tlr.py --story <id> --plan ... --mutmut-results ...` (default `status: built`).
- [x] `_bmad/custom/bmad-build-auto.toml` -- Mirror `Q-08` wave/KV-cache hygiene, `fixer-guard`, and `on_complete` TLR command.
- [x] `tests/unit/tooling/test_bmad_cli_drift.py` (new) -- Scan `_bmad/custom/*.toml` for `scripts/*.py` subcommands/flags and assert each exists in `--help`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/tooling/{test_scout_pack,test_agent_search,test_mutmut_batch,test_fixer_guard,test_tlr_mutmut_and_triage,test_bmad_cli_drift}.py` | Covers `--story` scouting, `--regex`, `--batch` + `exit 2` guards, `fixer-guard`, TLR `mutmut`/triage, and BMAD CLI drift |
| **L1b — TS/Vitest** | N/A | — | N/A: Python tooling and BMAD TOML/Markdown contracts only |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: No database, Redis, or SeaweedFS changes |
| **L3 — Contract** | N/A | — | N/A: No OpenAPI/connector schema changes |
| **L4 — Evals ($0)** | N/A | — | N/A: Deterministic CLI/prompt checks verified in L1a |
| **Security/Red-Team** | N/A | — | N/A: No auth/RBAC/SSRF runtime changes |
| **L5 — Playwright E2E** | N/A | — | N/A: No web UI or E2E spec changes |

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
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/ruff format --che…` |
| `mypy` | `PASS` | 0 | 51.87 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/mypy --strict app…` |
| `lint-tests` | `PASS` | 0 | 10.47 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python scripts/li…` |
| `english-dev-audit` | `PASS` | 0 | 18.61 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python -m pytest…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.19 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python -m pytest…` |
| `lint-imports` | `PASS` | 0 | 0.73 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.11 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python scripts/li…` |
| `rules-lint` | `PASS` | 0 | 0.18 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python scripts/ch…` |
| `governance-lint` | `PASS` | 0 | 3.40 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python scripts/li…` |
| `fixture-index` | `PASS` | 0 | 0.25 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python scripts/ge…` |
| `openapi-check` | `PASS` | 0 | 21.25 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python scripts/ex…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.20 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python scripts/ge…` |
| `coverage-gate` | `PASS` | 0 | 0.31 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python scripts/ag…` |
| `diff-cover` | `PASS` | 0 | 0.40 | `/home/romain/.gemini/antigravity/worktrees/ORCIA/nightly_mutmut_gate_finalization/.venv/bin/python -m diff_co…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Cache Hit / Duplicate `read_file` Rate | — (ORCIA_TRANSCRIPTS_DIR unset) |
| `R-READ-02` Full Reads / Matched Convs | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Always-On Rule Bytes | `AGENTS.md=3843 B`, `always-on=3854 B` |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
| Finding | Lens(es) | Verdict | Route | Evidence & Disposition |
|---|---|---|---|---|
| 3rd allowed `bmad-fixer-worker` attempt (`calls=3`) fails `gate --profile post-fixer` | `arch-orcia` #1 | `high` | `patch` | `fixer_guard.py:105` sets `cap_breached` at `calls>=3` and `gate_runner.py:380-383` applies it identically to `post-fixer`; extract `evaluate_gate_fixer_guard` in `fixer_guard.py` so `post-fixer` passes on `calls==3` when checks pass and `failures<2`. |
| `gate --profile post-fixer --story-id` lacks `fixer-guard` execution test | `verification-gap` #1 | `medium` | `patch` | `test_fixer_guard.py:191-246` only tested `post-worker` and `pre-merge`; add `post-fixer` pass/fail tests in `test_fixer_guard.py`. |
| Unhandled `FixerGuardError` in `gate_runner.py` on corrupt state / invalid `story_id` | `edge-case-hunter` #1, `arch-orcia` #3 | `medium` | `patch` | `gate_runner.py:381` calls `evaluate_fixer_guard_state` without catching `FixerGuardError`; handle inside `evaluate_gate_fixer_guard` to fail closed into `GateVerdict`. |
| `load_triage_fallback` omits `kebab=True` and `_pick` treats whitespace as truthy | `edge-case-hunter` #2 & #5, `arch-orcia` #2 | `medium` | `patch` | `mutmut_render.py:133` misses lowercase `triage-orc-03.json` for `--story ORC-03`, and L116 skips fallback keys on whitespace strings; fix both in `mutmut_render.py`. |
| Explicit `--triage-json` valid & missing-file guard unverified | `verification-gap` #2 | `medium` | `patch` | `test_tlr_mutmut_and_triage.py` only tested implicit discovery; add CLI tests for explicit valid and missing `--triage-json` + uppercase `--story`. |
| `mutmut_batch.py` pre-validation of `pyproject.toml`/`src/` per target | `edge-case-hunter` #3, `arch-orcia` #4 | `low` | `rejected` | Unlikely in normal generated manifests and adds extra preflight guard logic beyond `REQ-10`. |
| `mutmut_gate.py` ignores extra single-target flags alongside `--batch` | `edge-case-hunter` #4 | `low` | `rejected` | `--package`/`--batch` mutual exclusion is already enforced; rejecting ignored flags adds unnecessary CLI surface complexity. |
| `scout_story.py` error hint mentions `--targets` when `--story` is empty | `arch-orcia` #5 | `low` | `rejected` | Minor cosmetic prose; `REQ-09` mandates `exit 2` on empty story targets. |
