---
id: 6
type: story
title: "AD17-06: Split L4a/L4b evals and wire budget-capped live model evaluation harness in Nightly CI"
parent: epic-ad17-test-strategy-evolution
covers: [REQ-14, REQ-15, REQ-16]
okrs: [OKR-3]
invariants: [INV-4, INV-5]
context:
  - pyproject.toml
  - tests/conftest.py
  - packages/orcia-core/src/orcia_core/agents/llm_adapter.py
  - tests/evals/test_assistant_tool_output_injection.py
  - tests/evals/golden/assistant_tool_output_injection.jsonl
  - .github/workflows/ci.yml
  - .github/workflows/nightly-quality.yml
after: [1, 5]
refined: true
hitl: false
risk: high
---

# AD17-06: Split L4a/L4b evals and wire budget-capped live model evaluation harness in Nightly CI

## Description

**Track:** Track 3 — Live Model Evaluations (`L4b`) & Statistical Performance Testing (`P0`). **Dependencies:** `AD17-01`, `AD17-05`.
Split `L4` cognitive evals into `L4a` (`eval`, PR-blocking, `$0` `DeterministicCassetteLLM`) and `L4b` (`eval_live`, excluded from PR CI via `-m "not contract_fuzz and not perf and not eval_live"`, scheduled Nightly / manual dispatch on model or prompt-harness upgrades). Build a strictly budget-capped live evaluation harness measuring groundedness, phantom/cross-tenant citations, indirect prompt-injection resistance, and cross-version model drift comparisons with version traceability.

## Target Files & Modules

- `pyproject.toml` (modify: update `addopts` to exclude `eval_live` by default; register `eval_live` marker)
- `tests/evals/_live_eval_harness.py` (create: budget cap guard `ORCIA_L4B_MAX_BUDGET_USD`, model/prompt version metadata logger, drift comparator against prior JSON report)
- `tests/evals/test_live_model_evals_drift.py` (create: `@pytest.mark.eval_live` suite evaluating groundedness, phantom/cross-tenant citations, and indirect prompt injection resistance on real endpoint when configured, plus fail-closed budget enforcement)
- `tests/unit/tooling/test_live_eval_harness_budget.py` (create: `$0` hermetic unit test verifying spend-cap abort, version traceability payload, and drift diff logic without network calls)
- `.github/workflows/ci.yml` (modify: ensure `python-unit-evals-security` excludes `eval_live` and preserves `$0` PR cost)
- `.github/workflows/nightly-quality.yml` (modify: add scheduled/manual `live-model-evals-l4b` job gated by secret/env toggle and strict budget cap, uploading version-tagged drift artifact)
- `docs/testing-strategy.md` (modify: update §2 / §4 / §7.2 `L4a` vs `L4b` distinction if not already finalized in `AD17-01`)

## Requirements

- **REQ-14 — Split L4a Cassette vs L4b Live Evals:** WHEN registering eval suites in `pyproject.toml`, `tests/evals/` shall separate `$0` PR `L4a` from Nightly `L4b` (`eval_live`).
- **REQ-15 (OKR-3) — Budget-Capped Live Eval Harness:** WHEN `L4b` runs on Nightly or dispatch, the harness shall enforce a strict spend cap and record model-version diffs.
- **REQ-16 — Live Groundedness & Injection Drift Metrics:** WHEN `L4b` executes against real endpoints, the suite shall measure groundedness, phantom citations, cross-tenant leakage, and injection resistance.

## Invariants & Boundaries

- Binding invariants: `INV-4` (Existing L1-L5 Directory Taxonomy), `INV-5` (Zero-Dollar PR LLM Cost).
- Must not change: Default pytest runs (`addopts`) and PR CI (`ci.yml`) MUST remain 100% `$0` with zero outbound network calls (`tests/_fast_suite_socket_guard.py` preserved on `L4a`).

## Scoped AD-17 Test Layers

| Layer | Action | Target / Scope | Justification |
| --- | --- | --- | --- |
| `L1a — Python Unit` | `Create` | `tests/unit/tooling/test_live_eval_harness_budget.py` | Hermetic `$0` verification of budget cap, version metadata, and drift diffing |
| `L1b — TS / Vitest` | `N/A` | — | Backend LLM evaluation harness only |
| `L2 — PG18 / Redis / S3` | `N/A` | — | No database or Redis schema change |
| `L3 — Contract & Conformance` | `N/A` | — | No API schema or connector port change |
| `L4a — Cassette Evals ($0)` | `Extend` | `pyproject.toml`, `ci.yml` | Explicitly preserve `-m "not eval_live"` at `$0` on PRs |
| `L4b — Live Model Evals` | `Create` | `tests/evals/_live_eval_harness.py`, `test_live_model_evals_drift.py`, `nightly-quality.yml` | Groundedness, phantom/cross-tenant citations, injection resistance, model drift |
| `Security / Red-Team` | `N/A` | — | Canonical deterministic injection matrix stays in `tests/security/` (`AD17-05`) |
| `L5 — Playwright E2E` | `N/A` | — | No UI change |
| `Perf — Latency` | `N/A` | — | Covered in `AD17-07` |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-14 | Run `.venv/bin/pytest --collect-only tests/evals/` | `L4a` collected by default; `L4b` deselected unless `-m eval_live` | Collection & PR CI filter check |
| REQ-15 | Simulate spend exceeding `ORCIA_L4B_MAX_BUDGET_USD` in unit test | Harness aborts fail-closed before issuing next call and records version metadata | `test_live_eval_harness_budget.py` |
| REQ-16 | Run `eval_live` suite (stubbed endpoint in unit / real endpoint on Nightly dispatch) | Outputs groundedness, phantom citation, tenant leak, and injection resistance scores | `test_live_model_evals_drift.py` |

Verify: `.venv/bin/pytest tests/evals -m "eval and not eval_live" --no-cov -q` runs at `$0` and `.venv/bin/pytest tests/unit/tooling/test_live_eval_harness_budget.py --no-cov -q` passes.

**Definition of Done:**
- `.venv/bin/python scripts/agent_check.py static` and `scripts/agent_check.py full` exit `0` at `$0` LLM cost.
- `scripts/lint_tests.py` exits `0`.
- `nightly-quality.yml` validates clean YAML and defines the budget-capped `eval_live` job.

## References

- parent — `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/epic-ad17-test-strategy-evolution.md`, section Requirements
- adapter — `packages/orcia-core/src/orcia_core/agents/llm_adapter.py`
- evals — `tests/evals/test_assistant_tool_output_injection.py`, `tests/evals/golden/assistant_tool_output_injection.jsonl`
