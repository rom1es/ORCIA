---
id: 8
type: story
title: "AD17-08: Harden agent_check runner meta-tests for critical impact, receipt invalidation, fail-closed errors, and mutants"
parent: epic-ad17-test-strategy-evolution
covers: [REQ-19, REQ-20]
okrs: [OKR-4]
invariants: [INV-1]
context:
  - scripts/agent_check.py
  - scripts/agent_check_lib/receipts.py
  - scripts/agent_check_lib/coverage_gate.py
  - scripts/agent_check_lib/stages.py
  - scripts/run_mutmut_gate.py
  - tests/unit/tooling/test_agent_check_receipts_and_bounce.py
  - tests/unit/tooling/test_stage3_coverage_and_impact_recall.py
  - tests/unit/tooling/test_mutmut_gate.py
after: [2]
refined: true
hitl: false
risk: medium
---

# AD17-08: Harden agent_check runner meta-tests for critical impact, receipt invalidation, fail-closed errors, and mutants

## Description

**Track:** Track 4 — Meta-Testing the Governance System, Anti-Flakiness & Test Data (`P1`). **Dependencies:** `AD17-02`.
Close remaining self-test gaps for `scripts/agent_check.py`, `scripts/agent_check_lib/`, and `scripts/run_mutmut_gate.py` in `tests/unit/tooling/` using deterministic sentinel tests verifying: Tier-1/critical-file impact selection, receipt invalidation across all 4 axes (code, `.venv` dependency metadata, `lint_tests_ratchet.json`/`test_budgets.json` config, and `ORCIA_*` env), fail-closed behavior on missing/corrupted coverage XML or infra errors, and real catch of a synthetic surviving mutant.

## Target Files & Modules

- `tests/unit/tooling/test_agent_check_receipts_and_bounce.py` (extend: add explicit receipt invalidation tests for `.venv/*.dist-info` change, `test_budgets.json` config change, `ORCIA_*` env mutation, and `scripts/agent_check_lib/` source edit)
- `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` (extend: add sentinel test verifying critical Tier-1 file change selects impacted unit + PG18 + security tests and missing/corrupt `coverage.xml` fails closed with non-zero exit)
- `tests/unit/tooling/test_agent_check_stages_and_edge_cases.py` (extend: verify `run_stage_full` and `coverage_gate` fail closed on subprocess/infra errors without writing stale receipts)
- `tests/unit/tooling/test_mutmut_gate.py` (extend: add synthetic mutant fixture test proving `run_mutmut_gate` detects and rejects an injected surviving mutant / regression)
- `scripts/agent_check_lib/coverage_gate.py` (modify only if fail-closed missing-XML / error edge case needs tightening)

## Requirements

- **REQ-19 — Runner Meta-Test Sentinel Coverage:** WHEN testing `scripts/agent_check.py`, `tests/unit/tooling/` shall verify Tier-1 impact recall, dependency/env receipt invalidation, and missing-XML fail-closed exits.
- **REQ-20 (OKR-4) — Synthetic Mutant Regression Detection:** WHEN verifying `scripts/run_mutmut_gate.py`, tooling tests shall confirm deterministic detection of an injected synthetic surviving mutant.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Strict Anti-Bloat Guardrails).
- Must not change: Keep all `tests/unit/tooling/` tests socket-hermetic, `<= 1.0 s` per test (`agent_check.py budget`), and `<= 5` mocks (`<= 10` hard cap); do not touch production app/core packages.

## Scoped AD-17 Test Layers

| Layer | Action | Target / Scope | Justification |
| --- | --- | --- | --- |
| `L1a — Python Unit` | `Extend` | `tests/unit/tooling/test_agent_check_receipts_and_bounce.py`, `test_stage3_coverage_and_impact_recall.py`, `test_agent_check_stages_and_edge_cases.py`, `test_mutmut_gate.py` | Sentinel meta-tests for runner, receipts, coverage gate, and mutation gate |
| `L1b — TS / Vitest` | `N/A` | — | Python runner governance tooling only |
| `L2 — PG18 / Redis / S3` | `N/A` | — | No database or Redis runtime change |
| `L3 — Contract & Conformance` | `N/A` | — | No OpenAPI or connector port change |
| `L4a / L4b — Cognitive Evals` | `N/A` | — | No LLM eval change |
| `Security / Red-Team` | `N/A` | — | No runtime security matrix change |
| `L5 — Playwright E2E` | `N/A` | — | No UI flow change |
| `Perf — Latency` | `N/A` | — | No latency benchmark change |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-19 (Impact/Fail) | Touch critical Tier-1 file; delete/corrupt `coverage.xml` in `Stage 3` | Impact selects expected targets; `evaluate_tier1_coverage_xml` / `run_stage_full` exits non-zero with no receipt written | `test_stage3_coverage_and_impact_recall.py`, `test_agent_check_stages_and_edge_cases.py` |
| REQ-19 (Receipts) | Mutate code, `.venv` dist-info, config JSON, or `ORCIA_*` env var | Digest changes on every axis and invalidates prior receipt | `test_agent_check_receipts_and_bounce.py` |
| REQ-20 | Inject synthetic surviving mutant into gate runner fixture | `execute_mutmut_gate` / `run_mutmut_gate` fails closed citing the surviving mutant | `test_mutmut_gate.py` |

Verify: `.venv/bin/pytest tests/unit/tooling/ --no-cov -q` and `.venv/bin/python scripts/agent_check.py budget` pass within `<= 1.0 s` per test.

**Definition of Done:**
- `.venv/bin/python scripts/agent_check.py static` and `scripts/agent_check.py full` exit `0`.
- `.venv/bin/python scripts/agent_check.py budget` passes with zero new `slow_unit_test_allowlist` entries.
- `scripts/lint_tests.py` exits `0` (all tooling tests `<= 10` mocks).

## References

- parent — `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/epic-ad17-test-strategy-evolution.md`, section Requirements
- runner — `scripts/agent_check.py`, `scripts/agent_check_lib/receipts.py`, `scripts/agent_check_lib/coverage_gate.py`
- mutmut — `scripts/run_mutmut_gate.py`, `scripts/agent_check_lib/mutmut_gate.py`
