---
title: 'Budget Receipts and Digest-Verified Pre-Merge Verdict Reuse'
type: feature
ticket: '2'
created: '2026-12-13'
status: built
baseline_revision: 'e002e4f0d3d214797759ef7adbb54bd6d92a49e4'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - scripts/agent_check.py
  - scripts/agent_check_lib/receipts.py
  - scripts/agent_check_lib/budgets.py
  - scripts/agent_check_lib/gate_contracts.py
  - scripts/agent_check_lib/gate_fast_verdict.py
  - scripts/agent_check_lib/gate_runner.py
  - scripts/agent_check_lib/close_story.py
  - tests/unit/tooling/test_agent_check_receipts_and_bounce.py
  - tests/unit/tooling/test_close_story.py
  - tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-04, REQ-05, REQ-06, INV-3, INV-5, OKR-2
**Problem:** Step 4 (`budget`) in `close_story.py` has no receipt in `SKIPPABLE_STAGES` and re-runs raw `tests/unit` + `ESC` on every closure retry or doc-only edit, and Step 6 (`pre-merge`) re-executes all static/contract checks already verified in Step 3 (`pre-merge-fast`) before running `coverage-gate` and `diff-cover`.
**Approach:** Add `"budget"` to `SKIPPABLE_STAGES` keyed on `compute_code_digest(repo_root, env_info)` (honoring `--no-skip` and disabling caching on `--max-unit-test-s` overrides), persist digest-bound `pre-merge-fast` metadata (`worktree_digest`, `base_rev`, `skip_docs_site`), and add `--reuse-fast-verdict` on `gate --profile pre-merge` so Step 6 runs only `coverage-gate` + `diff-cover` on exact match and fails closed to all checks otherwise while emitting a complete `gate_verdict.json`.

## Boundaries & Constraints

**Always:** `INV-3` fail closed on any digest, `base_rev`, `skip_docs_site`, schema, or command mismatch and emit a complete `profile="pre-merge"` `gate_verdict.json` with zero `N/A (not run)` TLR regressions; `INV-5` keep every modified/created file `<= 400` lines and pass `ruff`, `mypy --strict`, `lint-imports`, `diff-cover >= 80%`.
**Never:** Merge `budget` (`--no-cov`) into `full`; omit prior static/contract check results from the final `.agent_check/gate_verdict.json`; allow `tests/unit/tooling/` regressions.

</frozen-after-approval>

## Tasks & Acceptance

**Execution:**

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

**Acceptance Criteria:**
- REQ-04/REQ-05/REQ-06 (`OKR-2`, `INV-3`, `INV-5`): `budget` skips unchanged/doc-only retries via `code_digest` and invalidates on code/`test_budgets.json` edits or `--no-skip`; Step 6 `--reuse-fast-verdict` executes only `coverage-gate` and `diff-cover` on exact `(worktree_digest, base_rev, skip_docs_site)` match, fails closed on any mismatch/corruption, and produces complete `gate_verdict.json` + TLR output with zero `N/A (not run)` regressions; all modified/created files are `<= 400` L.

## Review Triage Log
- **Quick (`quick`, flash):** 0 CRITICAL / 0 HIGH / 0 MEDIUM / 3 LOW (all 3 LOW resolved: strict `int` type check on `schema_version`, skip `worktree_digest` computation on direct `no_skip=True` calls, and explicit `max_unit_test_s` override receipt-bypass assertion). Verified `REQ-04..REQ-06`, `INV-3`, and `INV-5` (`<= 400 L` on all modified/created production files and new test file) on `.agent_check/tmp/diff-e002e4f0d3d2.diff`.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification |
|---|---|---|---|
| L1a | Extend | `tests/unit/tooling/test_agent_check_receipts_and_bounce.py`, `tests/unit/tooling/test_close_story.py`, new `tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py` | Pure Python tooling (`receipts.py`, `budgets.py`, `gate_contracts.py`, `gate_fast_verdict.py`, `gate_runner.py`, `close_story.py`, `agent_check.py`); hermetic `<= 1.0 s` |
| L1b | N/A | — | No frontend UI or TypeScript changes |
| L2 | N/A | — | No database, SQL, or integration fixture changes |
| L3 | N/A | — | No FastAPI router runtime or OpenAPI schema changes |
| L4 | N/A | — | No browser or LLM evaluation changes |
| Security | N/A | — | No auth, RBAC, SSRF, or redaction changes |
| L5 | N/A | — | No production runtime or performance benchmark target |

**Commands:** `.venv/bin/pytest tests/unit/tooling/test_agent_check_receipts_and_bounce.py tests/unit/tooling/test_budget_ci_override.py tests/unit/tooling/test_deterministic_gate_runner.py tests/unit/tooling/test_close_story.py tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py --no-cov --durations=10 -q`, `.venv/bin/python scripts/agent_check.py fmt-check ...`, `.venv/bin/python scripts/agent_check.py close-story`
