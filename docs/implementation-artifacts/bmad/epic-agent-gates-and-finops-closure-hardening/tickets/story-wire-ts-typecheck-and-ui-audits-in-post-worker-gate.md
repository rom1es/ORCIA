---
id: 1
type: story
title: "Wire TS Typecheck and Fast UI Audits in Post-Worker Gate"
parent: "epic-agent-gates-and-finops-closure-hardening"
covers: [REQ-01, REQ-02, REQ-03]
okrs: [OKR-1]
invariants: [INV-1, INV-2, INV-5]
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
after: []
refined: true
hitl: false
risk: medium
---

# Wire TS Typecheck and Fast UI Audits in Post-Worker Gate

## Description

Fix 1 (P0) wires TS `typecheck` and fast UI Vitest audit guardrails into `post-worker` and `post-fixer` gates (`_build_gate_plan_impl`) so frontend and cross-package breakages fail before `close-story`.

## Requirements

- **REQ-01 (OKR-1) — Post-Worker/Fixer TS Typecheck:** Reuse `resolve_ts_packages` from `scripts/agent_check_lib/static_gates.py` so touched TS packages run `pnpm --filter <pkg> typecheck` in `post-worker` and `post-fixer`.
- **REQ-02 (OKR-1) — Transitive `@orcia/web` Consumer Expansion:** When `resolve_ts_packages` selects `@orcia/ui` or `@orcia/api-client`, append `@orcia/web` (if `apps/web/package.json` exists) because `@orcia/web` depends on both via `workspace:*`.
- **REQ-03 (OKR-1) — Shell-Free Fast UI Vitest Guardrails:** When `.ts`, `.tsx`, `.js`, `.mjs`, `.json`, or `.css` files under `packages/ui` or `apps/web` are touched in `post-worker` or `post-fixer`, run sorted `*-audit.test.ts` and `*-audit.test.tsx` files (explicit argv paths, no shell globs) via `pnpm --filter @orcia/web exec vitest run` with `DEBUG_PRINT_LIMIT=1000`.

## Impact Analysis & Adjusted Plan

1. **Line-Cap & DAG (`INV-1`):** `gate_runner.py` is `367` L (`33` L headroom); `gate_contracts.py` is `177` L. Import `resolve_ts_packages` directly in `gate_runner.py` (`gate_runner -> static_gates -> gate_contracts`) and put pure helpers (`expand_ts_consumer_packages`, `resolve_ui_audit_test_files`) in `gate_contracts.py` to prevent import cycles and stay `<= 400 L`.
2. **Profile Isolation (`INV-2`):** Gate both checks behind `if profile in {"post-worker", "post-fixer"}:` so `pre-merge` does not duplicate `close_story` prechecks or break `pre-merge-fast` verdict reuse.
3. **Shell-Free Discovery & Env:** Subprocess execution uses no shell, so enumerate sorted audit test files under `apps/web` `__tests__` as package-relative POSIX paths; skip when none exist (keeps synthetic test repos clean). Default `DEBUG_PRINT_LIMIT=1000` in `run_deterministic_gates` `sub_env` (3 sample audit files ran in `~16s`). Normalize `touched_files` with `_norm_rel` before filtering.
4. **Steps:**
   - `gate_contracts.py`: add `TS_CODE_EXTS`, `expand_ts_consumer_packages`, `resolve_ui_audit_test_files`.
   - `gate_runner.py`: import `resolve_ts_packages`, wire `ts-typecheck:<pkg>` and `ui-vitest-audits` for `post-worker` and `post-fixer`, set `DEBUG_PRINT_LIMIT=1000`.
   - `test_deterministic_gate_runner.py`: cover `apps/web`, `packages/ui`, `packages/api-client`, transitive `@orcia/web`, UI-only audits, `pre-merge` exclusion, empty audit dir skip, and zero-trust failure/timeout contradiction.

## Invariants & Boundaries

- Binding: `INV-1`, `INV-2`, `INV-5`.
- Never pass raw globs to `subprocess`, never schedule these checks in `pre-merge`, and keep modified files `<= 400 L`.

## Verification

| Case | Scenario | Expected | Check |
| --- | --- | --- | --- |
| REQ-01 | Touched `apps/web` file in `post-worker`/`post-fixer` | `ts-typecheck:@orcia/web` scheduled | `L1a` `test_deterministic_gate_runner.py` |
| REQ-02 | Touched `packages/ui` or `packages/api-client` file | Selected pkg + transitive `@orcia/web` | `L1a` `test_deterministic_gate_runner.py` |
| REQ-03 | UI touch w/ audits vs `api-client`-only vs `pre-merge` | Audits only on UI touch in `post-worker`/`post-fixer` | `L1a` `test_deterministic_gate_runner.py` |
| INV-2 | Existing fast-verdict reuse tests | Pass with zero extra `pre-merge` checks | `L1a` `test_budget_receipts_and_fast_verdict_reuse.py` |

Verify: AD-17 layers: `tooling` (`L1a` only; `api`/`core`/`connectors`/`web`: N/A). Run `.venv/bin/pytest tests/unit/tooling/test_deterministic_gate_runner.py tests/unit/tooling/test_budget_receipts_and_fast_verdict_reuse.py -q` and `.venv/bin/python scripts/agent_check.py static` (`diff-cover >= 80%`).

## References

- epic — `docs/implementation-artifacts/bmad/epic-agent-gates-and-finops-closure-hardening/epic-agent-gates-and-finops-closure-hardening.md`, `REQ-01..REQ-03`
