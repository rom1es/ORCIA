---
date: 2026-12-11
story: "AD17-07"
domain: "Performance Benchmarks & CI Governance (feature)"
summary: "Upgrade @pytest.mark.perf to >= 100-sample warm statistical benchmarks with dispersion metrics, tracked baseline JSON, and per-operation SQL/HTTP/orchestration SLOs."
status: in-progress
route: full
baseline_commit: "de666aa12a97949a606d3ed992497b0c201c9fcc"  # pragma: allowlist secret
review_loop_iteration: 0
---

# AD17-07 — Statistical Performance Benchmarks & Per-Operation SLOs

- **Date**: 2026-12-11
- **Story / Sprint Key**: `AD17-07`
- **Capability(ies)**: `REQ-17`, `REQ-18` (`OKR-3`)
- **Author / Context**: Replace duplicated 20-sample `p95 <= 50 ms` prompt-assembly checks with a shared statistical benchmark runner (`>= 5` warm-up + `>= 100` measured samples, `p50/p95/p99/stddev/IQR`), tracked baseline JSON, per-operation SQL/HTTP/orchestration SLOs on `SharedIntegrationTopology`, and Nightly JSON artifact archiving with `--no-cov`. | Risk: `medium`
- **Associated Commits**: Pending atomic commits on `feat/epic-ad17-evolution` (base `de666aa1`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `medium` (`INV-2`, `INV-4`, `R-CORE-03`)
- **Traces**: `REQ-17`, `REQ-18`, `OKR-3`, `INV-2`, `INV-4`
- **Problem**: `@pytest.mark.perf` currently consists of two duplicated 20-sample `p95 <= 50 ms` prompt-assembly checks (`test_assistant_prompt_assembly_perf_postgres18.py` and `test_story_26_5_real_context_and_history_postgres18.py`) lacking `>= 100`-sample statistical power, dispersion telemetry (`p50`, `p95`, `p99`, `IQR`, `stddev`), tracked baseline comparison, HTTP/orchestration SLOs, and Nightly report archiving.
- **Approach**: Implement `tests/integration/_perf_benchmark.py` and `tests/integration/perf_slo_baseline.json`, migrate `test_assistant_prompt_assembly_perf_postgres18.py`, consolidate the duplicate perf block from `test_story_26_5_real_context_and_history_postgres18.py`, add HTTP overview and DBOS orchestration step SLOs in `tests/integration/api/test_critical_operations_perf_postgres18.py`, archive the statistical report in `.github/workflows/nightly-quality.yml`, sync `docs/testing-strategy.md`, and verify all statistical/SLO/workflow invariants in `tests/unit/tooling/test_perf_benchmark_stats.py`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
- **Scout Pack**: `.agent_check/tmp/scout_pack-story-ad17-07-statistical-perf-benchmarks-and-per-op-slos.md` (`0-token` pre-pass).
- **Existing Test Estate & Reuse Inventory**:
  - **Create**: `tests/integration/_perf_benchmark.py`, `tests/integration/perf_slo_baseline.json`, `tests/integration/api/test_critical_operations_perf_postgres18.py`, `tests/unit/tooling/test_perf_benchmark_stats.py`.
  - **Modify / Consolidate**: `tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py` (migrate + consolidate RAG/embedding setup), `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` (Tier-B removal of duplicate 20-sample `@pytest.mark.perf` function; functional test preserved), `.github/workflows/nightly-quality.yml`, `docs/testing-strategy.md`.
  - **Reuse Topology & Helpers**: `SharedIntegrationTopology` (`pg_and_redis_urls`, `isolated_worker_pg18_env`), `bootstrap_assistant_turn_workspace`, `assert_zero_hot_path_sql_defects`, `seed_resilience_run`, `DbosDurableWorkflowEngine.persist_step_and_commit_snapshot`.
  - **Standalone container exception**: `None` (`INV-2` strictly respected).

### 1.3 Acceptance Criteria
- `AC1 (REQ-17)`: `@pytest.mark.perf` benchmarks run explicit warm-up (`>= 5`) plus `>= 100` measured samples and record `p50`, `p95`, `p99`, `stddev`, and `IQR` while keeping warm-up iterations out of measured stats and SQL recording.
- `AC2 (REQ-18, OKR-3)`: Nightly CI (`perf-benchmarks-pg18`, `--no-cov`) enforces distinct SQL, HTTP, and orchestration SLOs against `tests/integration/perf_slo_baseline.json` and uploads `.agent_check/perf_benchmarks_report.json`; synthetic regressions fail closed.
- `AC3 (INV-2, INV-4, R-CORE-03)`: Perf tests reuse `SharedIntegrationTopology`, stay excluded from default `addopts`, PR CI (`ci.yml`), `resilience` auto-marking, and coverage instrumentation (`--no-cov`), and preserve OpenAPI `0-diff`.

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix
| Input / Condition | Expected Output / Guard | Canonical Layer & Action |
| :--- | :--- | :--- |
| Warm-up spikes followed by `>= 100` measured samples | Warm-up excluded; `p25/p50/p75/p95/p99/iqr/stddev` accurate; hooks wrap measured phase | `L1a` — `Create` (`test_perf_benchmark_stats.py`) |
| `sample_count < 100`, `warmup < 1`, negative/`NaN`/`Inf`, or inverted SLO | Fail-closed `ValueError` or `SloEvaluationResult(passed=False)` | `L1a` — `Create` (`test_perf_benchmark_stats.py`) |
| Latency `p95` or `p99` exceeds SLO or `baseline_p95_ms * ratio` | `evaluate_slo_against_baseline` returns `passed=False`; `assert_slo_passed` raises | `L1a` — `Create` (`test_perf_benchmark_stats.py`) |
| Real PG18 SQL, HTTP overview, and DBOS step commit (`>= 100` warm) | All 3 SLOs pass on `SharedIntegrationTopology` with atomic JSON report | `Perf` — `Create` / `Consolidate` (`test_*_perf_postgres18.py`) |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [ ] Create `tests/integration/perf_slo_baseline.json` and `tests/integration/_perf_benchmark.py`.
- [ ] Migrate `tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py`, remove duplicate `@pytest.mark.perf` block from `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py`, and create `tests/integration/api/test_critical_operations_perf_postgres18.py`.
- [ ] Update `.github/workflows/nightly-quality.yml` and `docs/testing-strategy.md`; create `tests/unit/tooling/test_perf_benchmark_stats.py`.

### 2.3 Backend API, Security & Contracts
- _None (OpenAPI 0-diff preserved via `scripts/export_openapi.py --check`)._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| AD-17 Layer | Status | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Create` | `tests/unit/tooling/test_perf_benchmark_stats.py` | Percentile/IQR/stddev math, warm-up split, SLO diffing, atomic report, CI/Nightly contracts | `<= 1.0 s`/test, `0` mocks, `@pytest.mark.story("AD17-07")` |
| **L1b — TS / Vitest** | `N/A` | — | Backend Nightly benchmark infrastructure only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | Non-perf functional PG18 suites unaffected | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No API route, OpenAPI schema, or connector port change | OpenAPI 0-diff checked |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No LLM quality eval change | `N/A` |
| **Security / Red-Team** | `N/A` | — | No security boundary change | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow change | `N/A` |
| **Perf — Latency** | `Create` / `Consolidate` | `tests/integration/_perf_benchmark.py`, `test_assistant_prompt_assembly_perf_postgres18.py`, `test_critical_operations_perf_postgres18.py` | `>= 100`-sample warm SLOs for SQL, HTTP, and orchestration step on `SharedIntegrationTopology` | `--no-cov` mandatory, excluded from PR CI & `resilience` |

---

## 3. Summary of Changes & Results (Post-Implementation)

_Pending implementation and verification._
