---
title: 'AD17-07: Upgrade @pytest.mark.perf to >= 100-sample warm benchmarks with dispersion stats and per-operation SLOs'
type: feature
ticket: 7
created: '2026-12-11'
status: done
baseline_revision: 'de666aa12a97949a606d3ed992497b0c201c9fcc'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: auto
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py
  - tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py
  - tests/integration/_shared_topology_fixture.py
  - .github/workflows/nightly-quality.yml
  - docs/testing-strategy.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-17, REQ-18, OKR-3, INV-2, INV-4

**Problem:** `@pytest.mark.perf` benchmarks currently duplicate a 20-sample `p95 <= 50 ms` prompt-assembly check without explicit warm-up/`>= 100`-sample statistical rigor, dispersion metrics (`p50`, `p95`, `p99`, `IQR`, `stddev`), tracked baseline comparison, HTTP/orchestration SLO coverage, or Nightly JSON artifact archiving.

**Approach:** Create `tests/integration/_perf_benchmark.py` and `tests/integration/perf_slo_baseline.json`, migrate `test_assistant_prompt_assembly_perf_postgres18.py` (with `ORCIA_ASSISTANT_RATE_LIMIT_MAX=500` and consolidated embedding/RAG setup), remove the duplicate `@pytest.mark.perf` block from `test_story_26_5_real_context_and_history_postgres18.py`, add HTTP and orchestration step SLOs in `tests/integration/api/test_critical_operations_perf_postgres18.py` on `SharedIntegrationTopology`, upload the JSON artifact in `.github/workflows/nightly-quality.yml`, sync `docs/testing-strategy.md`, and verify stats/SLO/CI contracts in `tests/unit/tooling/test_perf_benchmark_stats.py`.

## Boundaries & Constraints

**Always:** `INV-2` (`SharedIntegrationTopology` only, zero standalone containers), `INV-4` (preserve `L1`–`L5` directory layout; place new perf tests in `tests/integration/api/` so `resilience` auto-marker is not attached), `R-CORE-03` (`@pytest.mark.perf` excluded from default `addopts`, `ci.yml`, and ALL coverage via mandatory `--no-cov`), OpenAPI 0-diff (`scripts/export_openapi.py --check`), `tests/unit/tooling/test_perf_benchmark_stats.py` `<= 1.0 s`/test and `0` mocks, file size `<= 350` L.

**Never:** Never collect coverage on `@pytest.mark.perf` or include `-m perf` in PR CI (`.github/workflows/ci.yml`); never modify `scripts/lint_tests_ratchet.json` (`mutmut_verified_consolidations` must stay `[]`), `story-ad17-07-*.md`, `tickets.toml`, or `orcia_core`/`orcia_api` production code.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-17 | Warm-up exclusion & stats | `warmup >= 5`, `samples >= 100` (with warm-up spikes) | Warm-up excluded; `p25/p50/p75/p95/p99/stddev/iqr` computed on `>= 100` samples; hooks wrap measured phase only | `ValueError` on `< 1` warmup, `< 100` samples, negative/`NaN`/`Inf` |
| REQ-18 | Per-op SLO & baseline diff | Measured `p95`/`p99` vs `perf_slo_baseline.json` | Passes within `slo_p95_ms`, `slo_p99_ms`, and `baseline_p95_ms * max_p95_regression_ratio` | Fail-closed `SloEvaluationResult(passed=False)` & `AssertionError` |
| REQ-18 | Atomic JSON report emission | Parallel/sequential `record_perf_report_entry` | `flock`-guarded atomic JSON upsert tracking `operation_count` & `all_passed` | Raises on invalid baseline schema/inverted bounds |
| INV-2 / R-CORE-03 | CI / Nightly isolation | `pyproject.toml`, `ci.yml`, `nightly-quality.yml` | PR `ci.yml` runs `not perf`; Nightly `perf-benchmarks-pg18` runs `-m perf --no-cov` and uploads JSON | Zero `--cov` on `perf` |

</frozen-after-approval>

## Code Map

- `tests/integration/perf_slo_baseline.json` -- Tracked SLO & baseline percentiles for `sql_prompt_assembly_warm`, `http_assistant_workspace_overview_warm`, `orchestration_step_commit_warm`.
- `tests/integration/_perf_benchmark.py` -- Shared warm-up/`>= 100`-sample runner, percentile/IQR/stddev math, baseline loader/comparator, and `flock`-safe atomic JSON report emitter.
- `tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py` -- Migrated SQL hot-path perf test (`>= 100` warm samples, `assert_zero_hot_path_sql_defects`, `ORCIA_ASSISTANT_RATE_LIMIT_MAX=500`, consolidated RAG+embedding setup).
- `tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py` -- Remove duplicate 20-sample `test_story_26_5_warm_prompt_assembly_latency_perf_postgres18` & unused imports; keep functional test intact.
- `tests/integration/api/test_critical_operations_perf_postgres18.py` -- Per-operation HTTP (`GET /api/v1/assistant/workspaces/{ws_id}/overview`) and orchestration (`DbosDurableWorkflowEngine.persist_step_and_commit_snapshot`) `>= 100`-sample SLOs.
- `.github/workflows/nightly-quality.yml` -- Set `ORCIA_PERF_REPORT_PATH` and upload `perf-benchmarks-pg18-${{ github.sha }}` artifact (`--no-cov` preserved).
- `docs/testing-strategy.md` -- Sync §2, §3.4, §8.4 perf descriptions (`>= 100` warm samples, dispersion, per-op SLOs, Nightly artifact).
- `tests/unit/tooling/test_perf_benchmark_stats.py` -- Hermetic `$0` / `0`-mock unit tests (`<= 1.0 s`/test) covering math, warm-up isolation, regression failures, atomic report, and CI/Nightly marker contracts.

## Tasks & Acceptance

**Execution:**
- [x] Phase 0 artifacts (`scout_pack`, `.agent_check/story_intent.md`, plan, pre-edit TLR §1–§2).
- [x] Create `tests/integration/perf_slo_baseline.json` and `tests/integration/_perf_benchmark.py`.
- [x] Migrate `test_assistant_prompt_assembly_perf_postgres18.py`, deduplicate `test_story_26_5_real_context_and_history_postgres18.py`, and create `test_critical_operations_perf_postgres18.py`.
- [x] Update `.github/workflows/nightly-quality.yml` and `docs/testing-strategy.md`; create `tests/unit/tooling/test_perf_benchmark_stats.py`.
- [x] Run unit tests and real PG18 `-m perf --no-cov` suite, calibrate `perf_slo_baseline.json`, verify collection & OpenAPI 0-diff.
- [x] Commit implementation (`421ebe62`), run `lint_tests.py`, `post-worker` gate, `quick` review, `full`, `budget`, `pre-merge` gate, finalize TLR §3, `pnpm site:sync && pnpm site:check`, and close.

**Acceptance Criteria:**
- REQ-17: WHEN `@pytest.mark.perf` benchmarks run, `run_async_benchmark` executes explicit warm-up (`>= 5`) plus `>= 100` measured samples and records `p50`, `p95`, `p99`, `stddev`, and `IQR`.
- REQ-18 (OKR-3): WHEN Nightly CI evaluates `-m perf --no-cov`, it enforces distinct SQL, HTTP, and orchestration SLOs against `perf_slo_baseline.json` and uploads `.agent_check/perf_benchmarks_report.json`.
- INV-2 / INV-4 / R-CORE-03: All perf tests reuse `SharedIntegrationTopology`, stay excluded from default `addopts` / PR CI / coverage, and `export_openapi.py --check` stays 0-diff.

## Implementation Notes

- **Calibrated Real PG18 Measurements (`--no-cov`):**
  - `sql_prompt_assembly_warm` (`warmup=5`, `n=100`): `p50=22.755 ms`, `p95=29.903 ms`, `p99=34.778 ms`, `iqr=4.010 ms`, `stddev=4.071 ms`, `ratio=0.96x` (`limit_p95=50.000 ms`, `3356` measured SQL statements, `0` hot-path SQL defects).
  - `http_assistant_workspace_overview_warm` (`warmup=10`, `n=100`): `p50=16.035 ms`, `p95=20.435 ms`, `p99=22.802 ms`, `iqr=2.199 ms`, `stddev=2.077 ms`, `ratio=1.02x` (`limit_p95=50.000 ms`).
  - `orchestration_step_commit_warm` (`warmup=10`, `n=100`): `p50=15.855 ms`, `p95=20.642 ms`, `p99=23.858 ms`, `iqr=3.030 ms`, `stddev=2.942 ms`, `ratio=0.98x` (`limit_p95=50.000 ms`, `110` snapshots, `220` outbox rows).
- **Rate-Limiter Override & Directory Placement:** Set `ORCIA_ASSISTANT_RATE_LIMIT_MAX=500` in `test_assistant_prompt_assembly_perf_postgres18.py` so `>= 105` consecutive turns do not trigger the default 60 req/60s sliding-window limit; placed `test_critical_operations_perf_postgres18.py` in `tests/integration/api/` so `tests/conftest.py` does not auto-attach `@pytest.mark.resilience`.
- **Site Sync & Validation:** Ran `pnpm site:sync` before `agent_check.py full` so `test_sync_site_catalog_check_is_up_to_date` passed (`full-unit` `82.62s`), followed by `agent_check.py budget` (`tests/unit` `81.55s <= 120s`, `evals_security_contract` `30.56s <= 45s`, all unit tests `<= 1.0s`) and `pre-merge` gate (`13/13`).

## Plan Change Log

## Review Triage Log

| # | Lens | Location | Verdict | Route | Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `quick` (`flash`) | Staged diff `.agent_check/tmp/diff-de666aa12a97.diff` | `PASS` | `none` | `{"verdict": "PASS", "findings": []}` — `REQ-17`, `REQ-18`, `OKR-3`, `INV-2`, `INV-4`, `R-CORE-03` verified clean with zero findings. |

## Verification

### AD-17 Test Delta

| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Create` | `tests/unit/tooling/test_perf_benchmark_stats.py` | Deterministic warm-up split, percentile/IQR/stddev math, SLO regression failure, atomic report, CI/Nightly guard | `<= 1.0 s`/test, `0` mocks, `@pytest.mark.story("AD17-07")` |
| **L1b — TS / Vitest** | `N/A` | — | Backend Nightly benchmark infrastructure only | `N/A` |
| **L2 — PG18 / Redis / S3** | `N/A` | — | Non-perf functional PG18 suites unaffected (`test_story_26_5` functional test retained) | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No API route, OpenAPI schema, or connector port change | `scripts/export_openapi.py --check` 0-diff |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No LLM quality eval change | `N/A` |
| **Security / Red-Team** | `N/A` | — | No security boundary change | `N/A` |
| **L5 — Playwright E2E** | `N/A` | — | No UI flow change | `N/A` |
| **Perf — Latency** | `Create` / `Consolidate` | `tests/integration/_perf_benchmark.py`, `test_assistant_prompt_assembly_perf_postgres18.py`, `test_critical_operations_perf_postgres18.py` | `>= 100`-sample warm SLOs for SQL, HTTP, and orchestration step on `SharedIntegrationTopology` | `--no-cov` mandatory, excluded from PR CI & `resilience` |

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_perf_benchmark_stats.py --no-cov -q --durations=0`
- `.venv/bin/pytest tests/integration -m perf --no-cov -q -s`
- `.venv/bin/pytest tests/integration/api/test_story_26_5_real_context_and_history_postgres18.py --no-cov -q`
- `.venv/bin/pytest --collect-only tests/integration -m perf -q`
- `.venv/bin/pytest --collect-only tests/integration/resilience -m resilience -q`
- `.venv/bin/python scripts/export_openapi.py --check`
- `.venv/bin/python scripts/lint_tests.py`
- `.venv/bin/python scripts/agent_check.py static`
- `.venv/bin/python scripts/agent_check.py full --base-rev de666aa12a97949a606d3ed992497b0c201c9fcc --skip-docs-site`
- `.venv/bin/python scripts/agent_check.py budget`
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev de666aa12a97949a606d3ed992497b0c201c9fcc --skip-docs-site`
- `pnpm site:sync && .venv/bin/python scripts/check_implementation_docs.py && pnpm site:check`
