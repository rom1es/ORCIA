---
date: 2026-12-13
story: "2"
domain: "Tooling (feature)"
summary: "Add `code_digest`-keyed `budget` receipts honoring `--no-skip` and let Step 6 (`pre-merge --reuse-fast-verdict`) execute only `coverage-gate` and `diff-cover` when Step 3 (`pre-merge-fast`) passed on…"
status: built
route: dispatch
baseline_commit: "e002e4f0d3d214797759ef7adbb54bd6d92a49e4" # pragma: allowlist secret
review_loop_iteration: 0
---

# 2 — Budget Receipts and Digest-Verified Pre-Merge Verdict Reuse

- **Date**: 2026-12-13
- **Story / Sprint Key**: `2`
- **Capability(ies)**: `REQ-04`, `REQ-05`, `REQ-06`
- **Author / Context**: Add `code_digest`-keyed `budget` receipts honoring `--no-skip` and let Step 6 (`pre-merge --reuse-fast-verdict`) execute only `coverage-gate` and `diff-cover` when Step 3 (`pre-merge-fast`) passed on the identical `worktree_digest`, `base_rev`, and `skip_docs_site`, emitting a complete 15-check `gate_verdict.json`. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-04, REQ-05, REQ-06, INV-3, INV-5, OKR-2
**Problem:** Step 4 (`budget`) in `close_story.py` has no receipt in `SKIPPABLE_STAGES` and re-runs raw `tests/unit` + `ESC` on every closure retry or doc-only edit, and Step 6 (`pre-merge`) re-executes all static/contract checks already verified in Step 3 (`pre-merge-fast`) before running `coverage-gate` and `diff-cover`.
**Approach:** Add `"budget"` to `SKIPPABLE_STAGES` keyed on `compute_code_digest(repo_root, env_info)` (honoring `--no-skip` and disabling caching on `--max-unit-test-s` overrides), persist digest-bound `pre-merge-fast` metadata (`worktree_digest`, `base_rev`, `skip_docs_site`), and add `--reuse-fast-verdict` on `gate --profile pre-merge` so Step 6 runs only `coverage-gate` + `diff-cover` on exact match and fails closed to all checks otherwise while emitting a complete `gate_verdict.json`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-3` fail closed on any digest, `base_rev`, `skip_docs_site`, schema, or command mismatch and emit a complete `profile="pre-merge"` `gate_verdict.json` with zero `N/A (not run)` TLR regressions; `INV-5` keep every modified/created file `<= 400` lines and pass `ruff`, `mypy --strict`, `lint-imports`, `diff-cover >= 80%`.
**Never:** Merge `budget` (`--no-cov`) into `full`; omit prior static/contract check results from the final `.agent_check/gate_verdict.json`; allow `tests/unit/tooling/` regressions.

### 1.3 Acceptance Criteria
- REQ-04/REQ-05/REQ-06 (`OKR-2`, `INV-3`, `INV-5`): `budget` skips unchanged/doc-only retries via `code_digest` and invalidates on code/`test_budgets.json` edits or `--no-skip`; Step 6 `--reuse-fast-verdict` executes only `coverage-gate` and `diff-cover` on exact `(worktree_digest, base_rev, skip_docs_site)` match, fails closed on any mismatch/corruption, and produces complete `gate_verdict.json` + TLR output with zero `N/A (not run)` regressions; all modified/created files are `<= 400` L.

- **Ticket `verify`**: Unit tests in `test_agent_check_receipts_and_bounce.py`, `test_deterministic_gate_runner.py`, and `test_close_story.py` confirm `budget` receipt caching, fail-closed full 15-check fallback on digest/base_rev mismatch, and complete 15-check TLR verdict parity.

### 1.4 I/O, Edge Cases & Design Notes
_No I/O matrix recorded in plan._
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `scripts/agent_check_lib/receipts.py` -- Add `"budget"` to `SKIPPABLE_STAGES`
- [x] `scripts/agent_check_lib/budgets.py` -- Key `run_stage_budget()` receipt on `compute_code_digest`, honor `no_skip`, and disable caching when `max_unit_test_s` is overridden or `.git` is absent
- [x] `scripts/agent_check_lib/gate_contracts.py` -- Host `GateCheckSpec` and `GateCheckResult` shared dataclasses to prevent circular imports
- [x] `scripts/agent_check_lib/gate_fast_verdict.py` -- Persist and fail-closed validate `pre_merge_fast_verdict.json` against `worktree_digest`, `base_rev`, `skip_docs_site`, and expected check specs
- [x] `scripts/agent_check_lib/gate_runner.py` -- Persist/clear fast verdict on `skip_coverage=True` and reuse non-coverage check results when `reuse_fast_verdict=True` and validation passes
- [x] `scripts/agent_check.py` -- Wire `--reuse-fast-verdict` and `--no-skip` to `budget` and `gate`
- [x] `scripts/agent_check_lib/close_story.py` -- Forward `--no-skip` to `budget`/`full` and pass `--reuse-fast-verdict` on Step 6 (`pre-merge`) unless `--no-skip` is set
- [x] `tests/unit/tooling/test_agent_check_receipts_and_bounce.py` -- Add unit coverage for `budget` receipt caching, doc-only invariance, code/config invalidation, and `no_skip`
- [x] `tests/unit/tooling/test_close_story.py` -- Update Step 6 command assertion to include `--reuse-fast-verdict`
- [x] `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py` -- Add unit tests for Step 3 -> Step 6 fast-verdict reuse, TLR parity, fail-closed fallbacks, and `--no-skip` CLI wiring

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `tests/unit/tooling/test_agent_check_receipts_and_bounce.py`, `tests/unit/tooling/test_close_story.py`, new `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py` | Pure Python tooling (`receipts.py`, `budgets.py`, `gate_contracts.py`, `gate_fast_verdict.py`, `gate_runner.py`, `close_story.py`, `agent_check.py`); hermetic `<= 1.0 s` |
| L1b | N/A | — | No frontend UI or TypeScript changes |
| L2 | N/A | — | No database, SQL, or integration fixture changes |
| L3 | N/A | — | No FastAPI router runtime or OpenAPI schema changes |
| L4 | N/A | — | No browser or LLM evaluation changes |
| Security | N/A | — | No auth, RBAC, SSRF, or redaction changes |
| L5 | N/A | — | No production runtime or performance benchmark target |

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
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.92 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/mypy --strict apps/api apps/worker packages/…` |
| `lint-tests` | `PASS` | 0 | 9.68 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 15.08 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python -m pytest tests/unit/test_i18n_backen…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.74 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python -m pytest tests/unit/test_integration…` |
| `lint-imports` | `PASS` | 0 | 0.62 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.09 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/lint_spine.py --workspace doc…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.97 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/generate_test_fixture_index.p…` |
| `openapi-check` | `PASS` | 0 | 13.18 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/generate_vitest_openapi_mocks…` |
| `coverage-gate` | `PASS` | 0 | 0.31 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python scripts/agent_check_lib/coverage_gate…` |
| `diff-cover` | `PASS` | 0 | 0.42 | `/home/romain/Documents/Projects/ORCIA-agent-check-perf/.venv/bin/python -m diff_cover.diff_cover_tool /home/r…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `7,731,781` / `3,751,188` |
| Weighted Cost / Pro Share | `1,931,950.50` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `92.0%` / `5.0%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `a7791fcd-65c9-4f40-8eab-faedefad9105, c2d08e81-e3be-4a4e-83fe-5659d21eab6f` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 35 | 5,048,136 | 93.6% | 41,224 | 961,608.40 | 49.8% |
| `gemini-4-hydrogen-tiered-high` | 13 | 785,050 | 88.5% | 12,628 | 210,154.70 | 10.9% |
| `gemini-4-neon-high` | 23 | 1,898,595 | 89.4% | 34,078 | 760,187.40 | 39.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 5 | 712,924 |
| `other_tool` | 4 | 551,094 |
| `read_docs` | 2 | 46,145 |
| `read_src` | 11 | 703,262 |
| `read_test` | 11 | 1,207,908 |
| `run_test_or_check` | 10 | 1,387,359 |
| `shell_explore` | 15 | 1,358,326 |
| `write_docs` | 1 | 106,228 |
| `write_src` | 4 | 502,614 |
| `write_test` | 8 | 1,155,921 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Quick (`quick`, flash):** 0 CRITICAL / 0 HIGH / 0 MEDIUM / 3 LOW (all 3 LOW resolved: strict `int` type check on `schema_version`, skip `worktree_digest` computation on direct `no_skip=True` calls, and explicit `max_unit_test_s` override receipt-bypass assertion). Verified `REQ-04..REQ-06`, `INV-3`, and `INV-5` (`<= 400 L` on all modified/created production files and new test file) on `.agent_check/tmp/diff-e002e4f0d3d2.diff`.
