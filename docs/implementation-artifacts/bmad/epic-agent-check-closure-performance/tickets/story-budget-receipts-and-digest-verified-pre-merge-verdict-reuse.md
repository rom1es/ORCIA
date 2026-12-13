---
id: 2
type: story
title: "Budget Receipts and Digest-Verified Pre-Merge Verdict Reuse"
parent: "epic-agent-check-closure-performance"
covers: [REQ-04, REQ-05, REQ-06]
okrs: [OKR-2]
invariants: [INV-3, INV-5]
context:
  - scripts/agent_check_lib/budgets.py
  - scripts/agent_check_lib/receipts.py
  - scripts/agent_check_lib/gate_runner.py
  - scripts/agent_check_lib/close_story.py
  - scripts/agent_check.py
  - scripts/tlr_generator_lib/renderer.py
  - tests/unit/tooling/test_agent_check_receipts_and_bounce.py
  - tests/unit/tooling/test_deterministic_gate_runner.py
  - tests/unit/tooling/test_close_story.py
after: []
refined: true
hitl: false
risk: medium
---

# Budget Receipts and Digest-Verified Pre-Merge Verdict Reuse

## Description

Eliminates two deterministic redundancies in the 11-step `close-story` sequence (`scripts/agent_check_lib/close_story.py`): Step 4 (`budget`, `95.04s`) currently has no receipt in `SKIPPABLE_STAGES` and re-runs raw `tests/unit` + `ESC` on every retry even when `full` skips, and Step 6 (`pre-merge`, `44.4s`) re-executes all 13 static/contract checks already passed in Step 3 (`pre-merge-fast`, `43.5s`) before running the two coverage gates (`coverage-gate` + `diff-cover`, `0.93s`). Adding a `code_digest`-keyed `budget` receipt and digest-verified Step 3 -> Step 6 verdict merging saves ~138s on closure retries while keeping `.agent_check/gate_verdict.json` 100% populated for `generate_story_tlr.py`.

## Requirements

- **REQ-04 (OKR-2) — Code-Digest-Keyed `budget` Receipt:** Add `"budget"` to `SKIPPABLE_STAGES` in `scripts/agent_check_lib/receipts.py`, key it on `compute_code_digest(repo_root, env_info)` inside `run_stage_budget()` (`scripts/agent_check_lib/budgets.py`), and honor `--no-skip` from both `agent_check.py budget` and `close_story.py`.
- **REQ-05 (OKR-2) — Digest-Verified `pre-merge-fast` Verdict Reuse:** Persist `worktree_digest`, `base_rev`, and `skip_docs_site` metadata when Step 3 (`pre-merge-fast`) passes, and add `--reuse-fast-verdict` on `gate --profile pre-merge` (used by Step 6 in `close_story.py`) so that when `worktree_digest`, `base_rev`, and `skip_docs_site` match exactly, Step 6 executes only `coverage-gate` and `diff-cover` and writes an atomic 15-check `profile="pre-merge"` `gate_verdict.json`.
- **REQ-06 (OKR-2) — Fail-Closed Verdict Fallback & TLR Parity:** Whenever prior fast-verdict metadata is missing, corrupt, mismatched on `worktree_digest`/`base_rev`/`skip_docs_site`, or bypassed with `--no-skip`, Step 6 shall execute all 15 checks; `scripts/tlr_generator_lib/renderer.py` shall see zero `N/A (not run)` metrics.

## Invariants & Boundaries

- Binding invariants: `INV-3` (Fail-Closed Receipts & Full 15-Check TLR Verdict Parity), `INV-5` (`AD-17` Quality Gates & `<= 400 L` files).
- Forbidden shortcut: Never omit the 13 static/contract checks from the final `gate_verdict.json` written by Step 6 (`_format_gate_metrics` in `renderer.py` expects every check name).
- Never merge `budget` (`--no-cov`) into `full` (coverage instrumentation breaks raw `120s`/`45s` and `1.0s` SLAs).
- `scripts/test_budgets.json` is already hashed into `_runner_source_digest()`, so `code_digest` automatically invalidates `budget` receipts on budget config or test edits while remaining invariant to `docs/implementation-artifacts/` edits.

## Verification

| Case / ID | Given / When / Then | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-04 | Given `budget` passed for `code_digest` and only `docs/implementation-artifacts/` changes, when `budget` runs without `--no-skip`, then receipt skips; when code or `test_budgets.json` changes or `--no-skip` is passed, then suite executes | `SKIP [budget]: receipt ...` on doc-only/retry; full raw execution otherwise | `L1a` unit tests in `test_agent_check_receipts_and_bounce.py` & `test_close_story.py` |
| REQ-05 | Given Step 3 (`pre-merge-fast`) passed for `(worktree_digest, base_rev, skip_docs_site)`, when Step 6 runs with `--reuse-fast-verdict` on identical state, then only `coverage-gate` and `diff-cover` execute | Final `.agent_check/gate_verdict.json` has `profile="pre-merge"`, `passed=True`, and all 15 checks | `L1a` unit test in `test_deterministic_gate_runner.py` |
| REQ-06 | Given a dirty file edit, `base_rev` change, `skip_docs_site=False`, or corrupt fast verdict, when `--reuse-fast-verdict` runs, then all 15 checks execute fail-closed | Full 15-check execution and zero `N/A (not run)` entries in TLR | `L1a` unit tests in `test_deterministic_gate_runner.py` & `test_close_story.py` |

Verify: `tests/unit/tooling/` tests pass with updated `close-story` step expectations, `gate_verdict.json` passes `load_and_validate_gate_verdict()` and `_format_gate_metrics()`, and `diff-cover >= 80%` passes.

## References

- epic — `docs/implementation-artifacts/bmad/epic-agent-check-closure-performance/epic-agent-check-closure-performance.md`, Requirements `REQ-04..REQ-06`
- budgets — `scripts/agent_check_lib/budgets.py`, `run_stage_budget`
- gate-runner — `scripts/agent_check_lib/gate_runner.py`, `run_deterministic_gates` & `GateVerdict`
- close-story — `scripts/agent_check_lib/close_story.py`, `build_close_story_steps`
- tlr-renderer — `scripts/tlr_generator_lib/renderer.py`, `_format_gate_metrics` & `_format_verification_commands`

## Notes

- Note that `close_story.py` currently has `close_story.py` at 391 lines and `receipts.py` at 389 lines — extract small helpers into a dedicated leaf module if either file approaches the 400-line cap (`INV-5`).
