"""Hermetic L1a unit tests for statistical perf benchmarks, SLOs, and CI isolation (`AD17-07`)."""

from __future__ import annotations

import ast
import json
import math
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]
from tests.integration._perf_benchmark import (
    MIN_MEASURED_SAMPLES,
    DispersionStats,
    OperationSloSpec,
    assert_slo_passed,
    compute_dispersion_stats,
    compute_percentile,
    evaluate_slo_against_baseline,
    load_perf_slo_baseline,
    record_perf_report_entry,
    run_async_benchmark,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def _make_spec(
    *,
    operation: str = "op_sample",
    category: str = "sql",
    warmup_iterations: int = 5,
    sample_count: int = 100,
    slo_p95_ms: float = 50.0,
    slo_p99_ms: float = 100.0,
    baseline_p50_ms: float = 10.0,
    baseline_p95_ms: float = 20.0,
    baseline_p99_ms: float = 35.0,
    max_p95_regression_ratio: float = 2.5,
) -> OperationSloSpec:
    return OperationSloSpec(
        operation=operation,
        category=category,
        description="Synthetic test SLO spec",
        warmup_iterations=warmup_iterations,
        sample_count=sample_count,
        slo_p95_ms=slo_p95_ms,
        slo_p99_ms=slo_p99_ms,
        baseline_p50_ms=baseline_p50_ms,
        baseline_p95_ms=baseline_p95_ms,
        baseline_p99_ms=baseline_p99_ms,
        max_p95_regression_ratio=max_p95_regression_ratio,
    )


@pytest.mark.story("AD17-07")
def test_compute_percentile_and_dispersion_stats_exact() -> None:
    """Verify percentile interpolation, IQR, and sample stddev calculations."""
    samples = [float(i) for i in range(1, 101)]
    stats = compute_dispersion_stats(samples, warmup_count=5)
    assert stats.warmup_count == 5
    assert stats.sample_count == 100
    assert stats.min_ms == pytest.approx(1.0)
    assert stats.p25_ms == pytest.approx(25.75)
    assert stats.p50_ms == pytest.approx(50.5)
    assert stats.p75_ms == pytest.approx(75.25)
    assert stats.p95_ms == pytest.approx(95.05)
    assert stats.p99_ms == pytest.approx(99.01)
    assert stats.max_ms == pytest.approx(100.0)
    assert stats.iqr_ms == pytest.approx(49.5)
    assert stats.mean_ms == pytest.approx(50.5)
    assert stats.stddev_ms > 28.0

    single = compute_dispersion_stats([12.5], warmup_count=0)
    assert single.stddev_ms == 0.0
    assert single.iqr_ms == 0.0
    assert compute_percentile([42.0], 0.95) == 42.0


@pytest.mark.story("AD17-07")
@pytest.mark.parametrize(
    ("samples", "warmup", "quantile"),
    [
        ([], 1, 0.5),
        ([1.0, -0.1], 1, 0.5),
        ([1.0, math.nan], 1, 0.5),
        ([1.0, math.inf], 1, 0.5),
        ([True], 1, 0.5),
        ([1.0, 2.0], -1, 0.5),
        ([1.0, 2.0], 1, -0.1),
        ([1.0, 2.0], 1, 1.1),
    ],
)
def test_dispersion_stats_and_percentile_reject_invalid_inputs(
    samples: list[Any],
    warmup: int,
    quantile: float,
) -> None:
    """Reject empty, negative, non-finite, boolean, or out-of-range inputs fail-closed."""
    with pytest.raises(ValueError):
        if (
            not samples
            or any(
                isinstance(x, bool) or not math.isfinite(float(x)) or float(x) < 0.0
                for x in samples
            )
            or warmup < 0
        ):
            compute_dispersion_stats(samples, warmup_count=warmup)
        else:
            compute_percentile(samples, quantile)


@pytest.mark.story("AD17-07")
@pytest.mark.asyncio
async def test_run_async_benchmark_excludes_warmup_and_wraps_measured_phase() -> None:
    """Exclude warm-up spikes from stats and wrap only measured iterations with phase hooks."""
    events: list[str] = []
    seen_indices: list[int] = []
    spec = _make_spec(warmup_iterations=5, sample_count=100)

    async def _sample(idx: int) -> float:
        seen_indices.append(idx)
        return 999.0 if idx < 5 else 4.0 + (idx - 5) * 0.1

    stats = await run_async_benchmark(
        _sample,
        spec=spec,
        on_measured_phase_start=lambda: events.append(f"start@{len(seen_indices)}"),
        on_measured_phase_end=lambda: events.append(f"end@{len(seen_indices)}"),
    )
    assert seen_indices == list(range(105))
    assert events == ["start@5", "end@105"]
    assert stats.warmup_count == 5
    assert stats.sample_count == 100
    assert stats.max_ms < 20.0

    # Wall-clock fallback (sample_fn returns None) + cleanup hook on exception
    wall_stats = await run_async_benchmark(
        _noop_async,
        spec=_make_spec(warmup_iterations=2, sample_count=100),
    )
    assert wall_stats.sample_count == 100
    assert wall_stats.min_ms >= 0.0

    cleanup_events: list[str] = []

    async def _failing_sample(idx: int) -> float:
        if idx == 3:
            raise RuntimeError("boom")
        return 1.0

    with pytest.raises(RuntimeError, match="boom"):
        await run_async_benchmark(
            _failing_sample,
            spec=_make_spec(warmup_iterations=2, sample_count=100),
            on_measured_phase_start=lambda: cleanup_events.append("start"),
            on_measured_phase_end=lambda: cleanup_events.append("end"),
        )
    assert cleanup_events == ["start", "end"]


async def _noop_async(_idx: int) -> None:
    return None


@pytest.mark.story("AD17-07")
@pytest.mark.asyncio
async def test_run_async_benchmark_rejects_under_minimum_counts() -> None:
    """Reject warmup < 1 or sample_count < 100 before running any iterations."""
    with pytest.raises(ValueError, match="warmup_iterations"):
        await run_async_benchmark(
            _noop_async,
            spec=_make_spec(warmup_iterations=0, sample_count=100),
        )
    with pytest.raises(ValueError, match="sample_count"):
        await run_async_benchmark(
            _noop_async,
            spec=_make_spec(warmup_iterations=5, sample_count=99),
        )


@pytest.mark.story("AD17-07")
def test_evaluate_slo_against_baseline_passes_and_fails_closed() -> None:
    """Verify passing SLO, synthetic p95/p99/drift breaches, and sample-floor enforcement."""
    spec = _make_spec(
        slo_p95_ms=50.0,
        slo_p99_ms=90.0,
        baseline_p50_ms=10.0,
        baseline_p95_ms=20.0,
        baseline_p99_ms=35.0,
        max_p95_regression_ratio=1.5,  # drift limit = 30.0ms (< slo_p95_ms 50.0ms)
    )
    good_stats = compute_dispersion_stats([15.0] * 100, warmup_count=5)
    ok_res = evaluate_slo_against_baseline(good_stats, spec)
    assert ok_res.passed is True
    assert ok_res.violations == ()
    assert ok_res.effective_p95_limit_ms == pytest.approx(30.0)
    assert ok_res.p95_delta_ms == pytest.approx(-5.0)
    assert ok_res.p95_ratio_to_baseline == pytest.approx(0.75)

    # Synthetic regression breach: passes absolute slo_p95_ms=50ms, breaches 1.5x baseline (30ms)
    drift_samples = [18.0] * 90 + [36.0] * 10
    drift_stats = compute_dispersion_stats(drift_samples, warmup_count=5)
    drift_res = evaluate_slo_against_baseline(drift_stats, spec)
    assert drift_res.passed is False
    assert any("baseline_drift_limit_ms=30.000" in v for v in drift_res.violations)

    # Insufficient sample / warmup / p99 breach
    bad_stats = DispersionStats(
        warmup_count=1,
        sample_count=20,
        min_ms=1.0,
        p25_ms=10.0,
        p50_ms=20.0,
        p75_ms=40.0,
        p95_ms=55.0,
        p99_ms=95.0,
        max_ms=99.0,
        mean_ms=25.0,
        stddev_ms=12.0,
        iqr_ms=30.0,
    )
    bad_res = evaluate_slo_against_baseline(bad_stats, spec)
    assert bad_res.passed is False
    assert len(bad_res.violations) == 5
    with pytest.raises(AssertionError, match="Perf SLO failed"):
        assert_slo_passed(bad_res)


@pytest.mark.story("AD17-07")
def test_load_tracked_perf_slo_baseline_and_reject_invalid(tmp_path: Path) -> None:
    """Validate real perf_slo_baseline.json and fail-closed schema validation."""
    catalog = load_perf_slo_baseline()
    assert catalog.schema_version == 1
    assert catalog.min_warmup_iterations >= 5
    assert catalog.min_measured_samples >= MIN_MEASURED_SAMPLES
    assert set(catalog.operations.keys()) == {
        "sql_prompt_assembly_warm",
        "http_assistant_workspace_overview_warm",
        "orchestration_step_commit_warm",
    }
    assert {op.category for op in catalog.operations.values()} == {"sql", "http", "orchestration"}
    for op in catalog.operations.values():
        assert op.warmup_iterations >= 5
        assert op.sample_count >= 100
        assert op.slo_p95_ms <= op.slo_p99_ms

    base_op = {
        "category": "sql",
        "description": "x",
        "warmup_iterations": 5,
        "sample_count": 100,
        "slo_p95_ms": 50.0,
        "slo_p99_ms": 100.0,
        "baseline_p50_ms": 10.0,
        "baseline_p95_ms": 20.0,
        "baseline_p99_ms": 30.0,
        "max_p95_regression_ratio": 2.0,
    }
    bad_payloads: list[Any] = [
        [],
        {
            "schema_version": 2,
            "min_warmup_iterations": 5,
            "min_measured_samples": 100,
            "operations": {},
        },
        {
            "schema_version": 1,
            "min_warmup_iterations": 5,
            "min_measured_samples": 20,
            "operations": {},
        },
        {
            "schema_version": 1,
            "min_warmup_iterations": 5,
            "min_measured_samples": 100,
            "operations": {"bad": {**base_op, "category": "unknown"}},
        },
        {
            "schema_version": 1,
            "min_warmup_iterations": 5,
            "min_measured_samples": 100,
            "operations": {"bad_bounds": {**base_op, "slo_p95_ms": 120.0}},
        },
    ]
    for idx, payload in enumerate(bad_payloads):
        bad_file = tmp_path / f"bad_{idx}.json"
        bad_file.write_text(json.dumps(payload), encoding="utf-8")
        with pytest.raises(ValueError):
            load_perf_slo_baseline(bad_file)


@pytest.mark.story("AD17-07")
def test_record_perf_report_entry_accumulates_and_tracks_all_passed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Upsert operations atomically into JSON report and flip all_passed on breach."""
    report_file = tmp_path / "reports" / "perf.json"
    monkeypatch.setenv("ORCIA_PERF_REPORT_PATH", str(report_file))

    spec_ok = _make_spec(operation="sql_op", category="sql")
    res_ok = evaluate_slo_against_baseline(
        compute_dispersion_stats([12.0] * 100, warmup_count=5),
        spec_ok,
    )
    out_path = record_perf_report_entry(res_ok, metadata={"measured_sql_statements": 120})
    assert out_path == report_file
    assert_slo_passed(res_ok)

    data1 = json.loads(report_file.read_text(encoding="utf-8"))
    assert data1["operation_count"] == 1
    assert data1["all_passed"] is True
    assert data1["operations"]["sql_op"]["metadata"] == {"measured_sql_statements": 120}

    spec_fail = _make_spec(operation="http_op", category="http", slo_p95_ms=10.0, slo_p99_ms=20.0)
    res_fail = evaluate_slo_against_baseline(
        compute_dispersion_stats([15.0] * 100, warmup_count=5),
        spec_fail,
    )
    record_perf_report_entry(res_fail)
    data2 = json.loads(report_file.read_text(encoding="utf-8"))
    assert data2["operation_count"] == 2
    assert data2["all_passed"] is False
    assert set(data2["operations"].keys()) == {"sql_op", "http_op"}


@pytest.mark.story("AD17-07")
def test_perf_ci_isolation_nightly_artifact_and_dedup_ast() -> None:
    """Verify PR CI & coverage exclude perf, Nightly uploads JSON, and no duplicate perf."""
    pyproj = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    opts = pyproj["tool"]["pytest"]["ini_options"]
    assert "not perf" in opts["addopts"]
    assert any(m.startswith("perf:") for m in opts["markers"])

    ci_wf = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text("utf-8"))
    unit_run = next(
        s["run"]
        for s in ci_wf["jobs"]["python-unit-evals-security"]["steps"]
        if "-m pytest" in s.get("run", "")
    )
    pg18_run = next(
        s["run"]
        for s in ci_wf["jobs"]["python-integration-pg18"]["steps"]
        if "-m pytest" in s.get("run", "")
    )
    assert "not perf" in unit_run
    assert '-m "not perf"' in pg18_run

    nightly_wf = yaml.safe_load(
        (REPO_ROOT / ".github" / "workflows" / "nightly-quality.yml").read_text("utf-8")
    )
    perf_job = nightly_wf["jobs"]["perf-benchmarks-pg18"]
    run_steps = [s for s in perf_job["steps"] if "run" in s]
    perf_step = next(s for s in run_steps if "-m perf" in s["run"])
    assert "--no-cov" in perf_step["run"]
    assert "--cov " not in perf_step["run"]
    assert perf_step["env"]["ORCIA_PERF_REPORT_PATH"] == ".agent_check/perf_benchmarks_report.json"
    upload_step = next(
        s for s in perf_job["steps"] if s.get("uses", "").startswith("actions/upload-artifact")
    )
    assert upload_step["with"]["path"] == ".agent_check/perf_benchmarks_report.json"
    assert upload_step["with"]["if-no-files-found"] == "error"

    story_26_5_path = (
        REPO_ROOT
        / "tests"
        / "integration"
        / "api"
        / "test_story_26_5_real_context_and_history_postgres18.py"
    )
    assert "@pytest.mark.perf" not in story_26_5_path.read_text(encoding="utf-8")

    for rel in (
        "tests/integration/api/test_assistant_prompt_assembly_perf_postgres18.py",
        "tests/integration/api/test_critical_operations_perf_postgres18.py",
    ):
        tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"))
        test_fns = [
            n
            for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")
        ]
        assert test_fns, f"No test functions found in {rel}"
        for fn in test_fns:
            decs = [ast.unparse(d) for d in fn.decorator_list]
            assert any("pytest.mark.perf" in d for d in decs), (
                f"{rel}:{fn.name} missing @pytest.mark.perf"
            )
            assert any("pytest.mark.story" in d and "AD17-07" in d for d in decs), (
                f"{rel}:{fn.name} missing story"
            )
