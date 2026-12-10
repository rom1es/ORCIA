---
id: 2
type: story
title: "AD17-02: Expose Pydantic schema validator coverage, enforce absolute per-module floor, and add narrow no-throw marker"
parent: epic-ad17-test-strategy-evolution
covers: [REQ-05, REQ-06, REQ-07]
okrs: [OKR-1]
invariants: [INV-1, INV-4]
context:
  - pyproject.toml
  - scripts/agent_check_lib/tier1_risk.py
  - scripts/agent_check_lib/coverage_gate.py
  - scripts/lint_tests.py
  - scripts/lint_tests_lib/anti_padding.py
  - tests/unit/tooling/test_stage3_coverage_and_impact_recall.py
after: [1]
refined: true
hitl: false
risk: medium
---

# AD17-02: Expose Pydantic schema validator coverage, enforce absolute per-module floor, and add narrow no-throw marker

## Description

**Track:** Track 1 — Strategy Precision, Honest Coverage & Proportional Governance (`P0`). **Dependencies:** `AD17-01`.
Eliminate coverage blind spots in `apps/api/src/orcia_api/schemas/*` (replacing the blanket omit so `@field_validator`, `@model_validator`, and executable schema helpers are measured), enforce an explicit `>= 70%` absolute per-module floor alongside `>= 80%` aggregate domain checks while expanding `TIER1_DOMAIN_SPECS` to agent tool-security and worker resilience modules, and add a narrow, reasoned `@pytest.mark.no_throw_invariant` exception in `scripts/lint_tests.py`.

## Target Files & Modules

- `pyproject.toml` (modify: remove blanket `apps/api/src/orcia_api/schemas/*` omit or split pure DTO declarations from executable validator modules; register `no_throw_invariant` marker)
- `scripts/agent_check_lib/tier1_risk.py` (modify: add `TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT = 70.0` check and expand `TIER1_DOMAIN_SPECS` with `orcia_core/agents/` tool-security, `permissions/broker.py`, and `orcia_worker/{outbox_relay,dbos_workflow_runner}.py`)
- `scripts/agent_check_lib/coverage_gate.py` (modify: pass/report absolute per-module floor violations in `evaluate_tier1_coverage_xml` output)
- `scripts/lint_tests_lib/anti_padding.py` (modify: exempt `@pytest.mark.no_throw_invariant(reason=...)` only when non-empty `reason` and allowed category `idempotence|parser_acceptance` are supplied)
- `scripts/lint_tests.py` (modify: wire `no_throw_invariant` validation)
- `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py` (extend: test `>= 70%` per-module floor masking guard and expanded `TIER1_DOMAIN_SPECS`)
- `tests/unit/tooling/test_lint_tests_ratchet.py` (extend: verify `no_throw_invariant` allows valid reasoned idempotence/parser tests and rejects unreasoned no-assertion tests)
- `tests/unit/test_api_schemas_validators.py` (create: cover executable helpers/validators in `orcia_api/schemas/`)

## Requirements

- **REQ-05 — Measurable Schema Validator Coverage:** WHEN measuring coverage, `pyproject.toml` shall exclude only declarative schema definitions while exposing `@field_validator`, `@model_validator`, and helpers.
- **REQ-06 (OKR-1) — Per-Module Branch Floor & Tier-1 Expansion:** WHEN `scripts/agent_check_lib/tier1_risk.py` evaluates coverage, it shall enforce a `>= 70%` per-module floor and include agent-security and worker-resilience modules.
- **REQ-07 — Normalized No-Throw Invariant Marker:** IF a test carries `@pytest.mark.no_throw_invariant` with an explicit reason, THEN `scripts/lint_tests.py` shall allow justified idempotence or parser invariants.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Strict Anti-Bloat Guardrails), `INV-4` (Existing L1-L5 Directory Taxonomy).
- Must not change: `> 10` mocks ban remains strict; zero-assertion tests without a valid `@pytest.mark.no_throw_invariant(reason=..., category=...)` still fail `lint_tests.py`; any newly exposed Tier-1 module `< 80%` must meet floor before enforcement.

## Scoped AD-17 Test Layers

| Layer | Action | Target / Scope | Justification |
| --- | --- | --- | --- |
| `L1a — Python Unit` | `Extend` / `Create` | `tests/unit/tooling/test_stage3_coverage_and_impact_recall.py`, `test_lint_tests_ratchet.py`, `tests/unit/test_api_schemas_validators.py` | Lock floor enforcement, marker validation, and schema helper coverage |
| `L1b — TS / Vitest` | `N/A` | — | Python coverage and pytest lint scope only |
| `L2 — PG18 / Redis / S3` | `N/A` | — | No SQL or container persistence change |
| `L3 — Contract & Conformance` | `N/A` | — | No API route or OpenAPI payload change |
| `L4a / L4b — Cognitive Evals` | `N/A` | — | No prompt or LLM eval change |
| `Security / Red-Team` | `N/A` | — | Covered by `L1a` tooling tests; security matrices added in `AD17-05` |
| `L5 — Playwright E2E` | `N/A` | — | No UI flow change |
| `Perf — Latency` | `N/A` | — | No hot-path runtime change |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-05 | Run `coverage xml` on `orcia_api/schemas/` | Executable schema helpers/validators appear in `coverage.xml` | Tooling + schema unit test |
| REQ-06 | Synthetic XML with 95% mean module + 55% module in same domain | `evaluate_tier1_coverage_xml` returns `exit 1` citing `< 70%` per-module floor | `test_stage3_coverage_and_impact_recall.py` |
| REQ-07 | Zero-assertion test without marker vs with valid `no_throw_invariant` | Unmarked fails `[no-assertion]`; reasoned `idempotence`/`parser_acceptance` passes | `test_lint_tests_ratchet.py` |

Verify: `.venv/bin/python scripts/agent_check.py static` and `.venv/bin/pytest tests/unit/tooling/test_stage3_coverage_and_impact_recall.py tests/unit/tooling/test_lint_tests_ratchet.py tests/unit/test_api_schemas_validators.py --no-cov -q` pass with `0` violations.

**Definition of Done:**
- `.venv/bin/python scripts/agent_check.py static` and `.venv/bin/python scripts/agent_check.py impact` exit `0`.
- `.venv/bin/python scripts/lint_tests.py` exits `0`.
- `diff-cover >= 80%` passes via `scripts/agent_check.py full`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/epic-ad17-test-strategy-evolution.md`, section Requirements
- coverage — `pyproject.toml`, `[tool.coverage.run]`
- tier1 — `scripts/agent_check_lib/tier1_risk.py`, `evaluate_tier1_coverage_xml`
- lint — `scripts/lint_tests_lib/anti_padding.py`, `find_no_assertion_tests`
