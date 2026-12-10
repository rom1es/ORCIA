---
id: 7
type: story
title: "AD17-07: Upgrade @pytest.mark.perf to >= 100-sample warm benchmarks with dispersion stats and per-operation SLOs"
parent: epic-ad17-test-strategy-evolution
covers: [REQ-17, REQ-18]
okrs: [OKR-3]
invariants: [INV-2, INV-4]
context:
  - tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py
  - tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py
  - tests/integration/_shared_topology_fixture.py
  - .github/workflows/nightly-quality.yml
after: [1, 3]
refined: true
hitl: false
risk: medium
---

# AD17-07: Upgrade @pytest.mark.perf to >= 100-sample warm benchmarks with dispersion stats and per-operation SLOs

## Description

**Track:** Track 3 — Live Model Evaluations (`L4b`) & Statistical Performance Testing (`P1`). **Dependencies:** `AD17-01`, `AD17-03`.
Upgrade `@pytest.mark.perf` benchmarks from untargeted 20-sample `p95 <= 50 ms` prompt-assembly checks to a shared statistical benchmark utility enforcing explicit warm-up iterations, `>= 100` measured samples per operation, dispersion reporting (`p50`, `p95`, `p99`, `stddev`, `IQR`), tracked baseline comparison, and distinct per-operation SLOs across critical SQL queries, HTTP endpoints, and orchestration step execution in Nightly CI.

## Target Files & Modules

- `tests/integration/perf_slo_baseline.json` (create: tracked baseline SLO definitions and reference percentiles per operation)
- `tests/integration/_perf_benchmark.py` (create: shared warm-up + `>= 100`-sample benchmark runner, dispersion calculator, baseline comparator, and structured JSON report emitter)
- `tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py` (modify: migrate to `_perf_benchmark.py` with `>= 100` warm samples and consolidate duplicate 20-sample check from `test_story_26_5_real_context_and_history_postgres18.py`)
- `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` (modify: remove duplicate 20-sample `@pytest.mark.perf` block once covered by canonical perf suite)
- `tests/integration/resilience/test_critical_operations_perf_postgres18.py` or `tests/integration/api/test_critical_operations_perf_postgres18.py` (create: per-operation SLOs for critical HTTP endpoint and orchestration step under `SharedIntegrationTopology`)
- `tests/unit/tooling/test_perf_benchmark_stats.py` (create: unit tests for percentile/IQR/stddev math and baseline-regression failure logic)
- `.github/workflows/nightly-quality.yml` (modify: archive statistical perf JSON report artifact from `perf-benchmarks-pg18`)

## Requirements

- **REQ-17 — Statistical Warm-Up & Dispersion Benchmarks:** WHEN `@pytest.mark.perf` benchmarks execute, the runner shall run explicit warm-up plus `>= 100` samples and record `p50`, `p95`, `p99`, and dispersion.
- **REQ-18 (OKR-3) — Per-Operation SLOs & Baseline Diff:** WHEN Nightly CI evaluates `@pytest.mark.perf`, it shall enforce per-operation SQL, HTTP, and orchestration SLOs against a tracked baseline.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Shared Container Topology), `INV-4` (Existing L1-L5 Directory Taxonomy).
- Must not change: Keep `@pytest.mark.perf` excluded from default runs (`addopts`) and ALL coverage instrumentation (`--no-cov` mandatory per `R-CORE-03`); reuse `SharedIntegrationTopology`.

## Scoped AD-17 Test Layers

| Layer | Action | Target / Scope | Justification |
| --- | --- | --- | --- |
| `L1a — Python Unit` | `Create` | `tests/unit/tooling/test_perf_benchmark_stats.py` | Deterministic math verification for warm-up split, IQR/stddev, and SLO diffing |
| `L1b — TS / Vitest` | `N/A` | — | Backend Nightly benchmark infrastructure only |
| `L2 — PG18 / Redis / S3` | `N/A` | — | Non-perf functional PG18 suites unaffected |
| `L3 — Contract & Conformance` | `N/A` | — | No OpenAPI contract change |
| `L4a / L4b — Cognitive Evals` | `N/A` | — | No LLM quality eval change |
| `Security / Red-Team` | `N/A` | — | No security policy change |
| `L5 — Playwright E2E` | `N/A` | — | No UI flow change |
| `Perf — Latency` | `Create` / `Consolidate` | `tests/integration/_perf_benchmark.py`, `test_assistant_prompt_assembly_perf_postgres18.py`, `test_critical_operations_perf_postgres18.py` | `>= 100`-sample warm SLOs for SQL, HTTP, and orchestration step |

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-17 | Run `_perf_benchmark.py` unit tests and `-m perf --no-cov` | Warm-up excluded; `len(samples) >= 100`; `p50/p95/p99/iqr/stddev` logged | `test_perf_benchmark_stats.py` + `pytest -m perf` |
| REQ-18 | Inject synthetic latency breach above tracked baseline in unit test; run Nightly perf suite | Regression fails closed against per-operation SLO; real PG18 suite passes within SLOs | `test_perf_benchmark_stats.py` + `pytest -m perf --no-cov` |

Verify: `.venv/bin/pytest tests/unit/tooling/test_perf_benchmark_stats.py --no-cov -q` and `.venv/bin/pytest tests/integration -m perf --no-cov -q` pass with `>= 100` samples per SLO.

**Definition of Done:**
- `.venv/bin/python scripts/agent_check.py static` exits `0`.
- `scripts/lint_tests.py` exits `0` (`mutmut` or explicit justification if consolidating duplicate `test_story_26_5` perf block).
- `.venv/bin/pytest tests/integration -m perf --no-cov -q` passes with dispersion JSON output.

## References

- parent — `docs/implementation-artifacts/bmad/epic-ad17-test-strategy-evolution/epic-ad17-test-strategy-evolution.md`, section Requirements
- perf — `tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py`
- nightly — `.github/workflows/nightly-quality.yml`
