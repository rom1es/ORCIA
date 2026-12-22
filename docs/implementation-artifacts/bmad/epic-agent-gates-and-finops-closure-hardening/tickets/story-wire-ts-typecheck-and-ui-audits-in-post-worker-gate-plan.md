---
title: 'Wire TS Typecheck and Fast UI Audits in Post-Worker Gate'
type: feature
ticket: '1'
created: '2026-12-22'
status: built
plan_conv_id: 'a9530cc5-1704-45d7-a06a-2834fc2b7fa4'
baseline_revision: 'bab049cca6391b79ed7f4d1926fcc40e3c08e1b2' # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - scripts/agent_check_lib/gate_runner.py
  - scripts/agent_check_lib/gate_contracts.py
  - scripts/agent_check_lib/static_gates.py
  - scripts/agent_check.py
  - apps/web/package.json
  - packages/ui/package.json
  - packages/api-client/package.json
  - apps/web/vitest.config.ts
  - tests/unit/tooling/test_deterministic_gate_runner.py
  - tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, INV-1, INV-2, INV-5, OKR-1

**Problem:** `post-worker` and `post-fixer` gates skip TS `typecheck` and fast UI Vitest audits, letting frontend regressions slip until `close-story`.

**Approach:** Reuse `resolve_ts_packages` in `gate_runner.py` for `post-worker`/`post-fixer`, add pure consumer-expansion and shell-free audit discovery helpers in `gate_contracts.py`, default `DEBUG_PRINT_LIMIT=1000`, and extend `L1a` tests.

## Boundaries & Constraints

**Always:**
- **INV-1:** Keep `gate_runner.py <= 400 L` (`367 -> ~383 L`) via leaf helpers in `gate_contracts.py`; acyclic DAG (`gate_runner -> static_gates -> gate_contracts`).
- **INV-2:** Gate `ts-typecheck:<pkg>` and `ui-vitest-audits` behind `if profile in {"post-worker", "post-fixer"}:`; never in `pre-merge`.
- **INV-5:** Extend `test_deterministic_gate_runner.py`; pass `test_budget_receipts_and_fast_verdict_reuse.py` and `agent_check.py static` (`diff-cover >= 80%`).
- Normalize `touched_files` with `_norm_rel`; pass sorted explicit POSIX paths (no globs) to `vitest run`.

**Never:**
- Pass raw globs (`*`) to `subprocess`, schedule these in `pre-merge`, edit `static_gates.py`/TS configs, or touch epic tickets `2`, `3`, `4`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input | Expected Output | Error / Edge |
|---|---|---|---|---|
| REQ-01 | Web edit | Normalized `@orcia/web` code path (`post-worker`/`post-fixer`) | `ts-typecheck:@orcia/web` (`pnpm --filter @orcia/web typecheck`) | Non-zero/timeout fails gate |
| REQ-02 | Shared pkg edit | `@orcia/ui` or `@orcia/api-client` code path + `apps/web/package.json` | Selected pkg + deduped transitive `@orcia/web` | Absent web manifest omits `@orcia/web` |
| REQ-03 | UI audit trigger | `@orcia/ui`/`@orcia/web` ext in `TS_CODE_EXTS` + audit tests exist | `ui-vitest-audits` (`pnpm --filter @orcia/web exec vitest run <sorted>`), `DEBUG_PRINT_LIMIT=1000` | No audit tests or missing web manifest skips check |
| REQ-03 | Non-UI / docs | `@orcia/api-client`-only or `.md` touch | Client runs typechecks only; `.md` runs neither | No error |
| INV-2 | `pre-merge` | `profile="pre-merge"` + TS/UI files | Zero TS/audit checks; count `15`/`17` & fast-verdict intact | Unchanged |
| INV-5 | Zero-trust | Failing/timeout TS or audit check + worker `passed: True` | `passed is False`, `worker_claim_contradicted is True` | Records code/timeout |

</frozen-after-approval>

## Code Map

Scout pack: `.agent_check/tmp/scout_pack-story-wire-ts-typecheck-and-ui-audits-in-post-worker-gate.md`

- `scripts/agent_check_lib/gate_contracts.py` (`177` L) -- Add `TS_CODE_EXTS`, `expand_ts_consumer_packages`, `resolve_ui_audit_test_files`.
- `scripts/agent_check_lib/gate_runner.py` (`367` L) -- Import `resolve_ts_packages`; wire checks in `_build_gate_plan_impl` (`L104-171`); `sub_env.setdefault("DEBUG_PRINT_LIMIT", "1000")` (`L280`).
- `scripts/agent_check_lib/static_gates.py` (`L66-88`, read-only) -- Reuse `resolve_ts_packages(..., force_all=False)`.
- `tests/unit/tooling/test_deterministic_gate_runner.py` -- Extend with `L1a` matrix & env tests.

## Tasks & Acceptance

**Execution:**
- [x] `scripts/agent_check_lib/gate_contracts.py` -- Add `TS_CODE_EXTS = (".ts", ".tsx", ".js", ".mjs", ".json", ".css")`, `expand_ts_consumer_packages(repo_root, selected)`, and `resolve_ui_audit_test_files(repo_root, touched_files)` (normalized `_norm_rel`, sorted `rglob("*")` under `apps/web/src/__tests__` ending `("-audit.test.ts", "-audit.test.tsx")` as web-relative POSIX paths) -- Honors `INV-1`.
- [x] `scripts/agent_check_lib/gate_runner.py` -- Import `resolve_ts_packages`, normalize `touched_files`, append `ts-typecheck:<pkg>` and `ui-vitest-audits` only for `post-worker`/`post-fixer`, and default `DEBUG_PRINT_LIMIT=1000` in `sub_env` -- Delivers `REQ-01..REQ-03`, `INV-1`, `INV-2`.
- [x] `tests/unit/tooling/test_deterministic_gate_runner.py` -- Cover all I/O matrix rows, root manifest trigger, `DEBUG_PRINT_LIMIT` default/override, and `pre-merge` exclusion -- Proves `REQ-01..REQ-03`, `INV-2`, `INV-5`, `OKR-1`.

**Acceptance Criteria:**
- REQ-01..03: WHEN TS/UI files change in `post-worker`/`post-fixer`, the planner schedules exact `ts-typecheck:<pkg>` (with transitive `@orcia/web`) and shell-free `ui-vitest-audits` with `DEBUG_PRINT_LIMIT=1000`.
- INV-1/INV-2: `gate_runner.py <= 400 L` with acyclic imports; `pre-merge` schedules neither check and fast-verdict reuse passes.

## Implementation Notes
- Added `TS_CODE_EXTS`, `_UI_AUDIT_TEST_SUFFIXES`, `expand_ts_consumer_packages`, and `resolve_ui_audit_test_files` in `scripts/agent_check_lib/gate_contracts.py` (`212` L).
- Imported `resolve_ts_packages` in `scripts/agent_check_lib/gate_runner.py` (`380` L, `<= 400` L), normalized `touched_files` via `_norm_rel`, gated `ts-typecheck:<pkg>` and `ui-vitest-audits` behind `profile in {"post-worker", "post-fixer"}`, and defaulted `DEBUG_PRINT_LIMIT=1000` in `sub_env`.
- Extended `tests/unit/tooling/test_deterministic_gate_runner.py` to cover all I/O matrix rows, root manifests, all `TS_CODE_EXTS`, missing `__tests__`/web manifest skips, `pre-merge` exclusion, zero-trust failure/timeout contradiction, and `DEBUG_PRINT_LIMIT` default/override.
- Verification: `pytest` (77 passed in 2 files), `gate --profile post-worker --auto-format --story-id story-wire-ts-typecheck-and-ui-audits-in-post-worker-gate` (`PASS [gate:post-worker]: 6/6 checks`).

## Plan Change Log

## Review Triage Log
- `quick` (`fdc12884-133b-4230-8412-5d60dd37ae85`): No unmet ACs, broken invariants, or concrete bugs found.
- `tests/unit/tooling/test_deterministic_gate_runner.py` (`423 -> 637 L`) — verdict: `false` (non-defect; rejected). Per `scripts/agent_check_lib/finops_helpers.py:215-216`, `tests/**` is warn-only for `<= 400 L`, and frozen `INV-5` explicitly requires extending `test_deterministic_gate_runner.py`; production files remain well under cap (`gate_contracts.py` `212 L`, `gate_runner.py` `380 L`).

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariant |
|---|---|---|---|
| L1a | Extend | `tests/unit/tooling/test_deterministic_gate_runner.py` | Covers `REQ-01..03`, `INV-2`, `INV-5`, `OKR-1`. |
| L1b | N/A | None | Python CLI tooling only; no web runtime code changed. |
| L2 | N/A | None | No API/DBOS/PG18/Redis/storage touched. |
| L3 | N/A | None | No UI routes or E2E flows changed. |
| L4 | N/A | None | No LLM prompts/agents/cassettes touched. |
| Security | N/A | None | No auth/IAM/SSRF boundary; shell-free argv tested in `L1a`. |
| L5 | N/A | None | No perf/DB hot path changed. |

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_deterministic_gate_runner.py tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py --no-cov -q` -- exit 0.
- `.venv/bin/python scripts/agent_check.py static` -- exit 0, `gate_runner.py <= 400 L`.
