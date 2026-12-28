"""Shared statistical performance benchmark runner, SLO evaluator, and JSON reporter."""

from __future__ import annotations

import fcntl
import json
import math
import os
import statistics
import subprocess
import sys
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

MIN_WARMUP_ITERATIONS = 1
MIN_MEASURED_SAMPLES = 100
DEFAULT_BASELINE_PATH = Path(__file__).resolve().parent / "perf_slo_baseline.json"
PERF_REPORT_PATH_ENV = "ORCIA_PERF_REPORT_PATH"
DEFAULT_REPORT_PATH = Path(".agent_check/perf_benchmarks_report.json")
VALID_CATEGORIES = ("sql", "http", "orchestration")


@dataclass(frozen=True, slots=True)
class OperationSloSpec:
    """Per-operation warm-up, sample-size, and latency SLO specification."""

    operation: str
    category: str
    description: str
    warmup_iterations: int
    sample_count: int
    slo_p95_ms: float
    slo_p99_ms: float
    baseline_p50_ms: float
    baseline_p95_ms: float
    baseline_p99_ms: float
    max_p95_regression_ratio: float


@dataclass(frozen=True, slots=True)
class PerfBaselineCatalog:
    """Validated collection of tracked per-operation SLO baselines."""

    schema_version: int
    min_warmup_iterations: int
    min_measured_samples: int
    operations: dict[str, OperationSloSpec]


@dataclass(frozen=True, slots=True)
class DispersionStats:
    """Percentile and dispersion statistics computed over measured samples."""

    warmup_count: int
    sample_count: int
    min_ms: float
    p25_ms: float
    p50_ms: float
    p75_ms: float
    p95_ms: float
    p99_ms: float
    max_ms: float
    mean_ms: float
    stddev_ms: float
    iqr_ms: float


@dataclass(frozen=True, slots=True)
class SloEvaluationResult:
    """Outcome of evaluating measured dispersion stats against a tracked SLO spec."""

    operation: str
    category: str
    passed: bool
    stats: DispersionStats
    spec: OperationSloSpec
    p95_delta_ms: float
    p95_ratio_to_baseline: float
    effective_p95_limit_ms: float
    violations: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Serialize evaluation result into a JSON-compatible dictionary."""
        return {
            "operation": self.operation,
            "category": self.category,
            "passed": self.passed,
            "stats": asdict(self.stats),
            "spec": asdict(self.spec),
            "p95_delta_ms": self.p95_delta_ms,
            "p95_ratio_to_baseline": self.p95_ratio_to_baseline,
            "effective_p95_limit_ms": self.effective_p95_limit_ms,
            "violations": list(self.violations),
        }


def compute_percentile(sorted_values: Sequence[float], quantile: float) -> float:
    """Compute linear-interpolated percentile over pre-sorted non-empty numeric values."""
    if not sorted_values:
        raise ValueError("sorted_values must not be empty")
    if isinstance(quantile, bool) or not math.isfinite(quantile) or not 0.0 <= quantile <= 1.0:
        raise ValueError(f"quantile must be within [0.0, 1.0], got {quantile!r}")
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    pos = quantile * (len(sorted_values) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return float(sorted_values[lo])
    frac = pos - lo
    return float(sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * frac)


def compute_dispersion_stats(
    samples_ms: Sequence[float],
    *,
    warmup_count: int,
) -> DispersionStats:
    """Compute percentiles, mean, stddev, and IQR over non-negative finite ms samples."""
    if isinstance(warmup_count, bool) or warmup_count < 0:
        raise ValueError(f"warmup_count must be >= 0, got {warmup_count!r}")
    if not samples_ms:
        raise ValueError("samples_ms must not be empty")
    validated: list[float] = []
    for raw in samples_ms:
        if isinstance(raw, bool):
            raise ValueError(f"Invalid boolean sample value: {raw!r}")
        val = float(raw)
        if not math.isfinite(val) or val < 0.0:
            raise ValueError(f"Sample latency must be finite and >= 0.0 ms, got {raw!r}")
        validated.append(val)

    ordered = sorted(validated)
    p25 = compute_percentile(ordered, 0.25)
    p75 = compute_percentile(ordered, 0.75)
    stddev = statistics.stdev(validated) if len(validated) >= 2 else 0.0
    return DispersionStats(
        warmup_count=warmup_count,
        sample_count=len(validated),
        min_ms=ordered[0],
        p25_ms=p25,
        p50_ms=compute_percentile(ordered, 0.50),
        p75_ms=p75,
        p95_ms=compute_percentile(ordered, 0.95),
        p99_ms=compute_percentile(ordered, 0.99),
        max_ms=ordered[-1],
        mean_ms=statistics.fmean(validated),
        stddev_ms=stddev,
        iqr_ms=p75 - p25,
    )


def _require_int(obj: dict[str, Any], key: str, *, minimum: int) -> int:
    val = obj.get(key)
    if isinstance(val, bool) or not isinstance(val, int) or val < minimum:
        raise ValueError(f"{key} must be an int >= {minimum}, got {val!r}")
    return val


def _require_pos_float(obj: dict[str, Any], key: str) -> float:
    val = obj.get(key)
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{key} must be a positive number, got {val!r}")
    fval = float(val)
    if not math.isfinite(fval) or fval <= 0.0:
        raise ValueError(f"{key} must be finite and > 0.0, got {val!r}")
    return fval


def load_perf_slo_baseline(path: Path | None = None) -> PerfBaselineCatalog:
    """Load and validate `perf_slo_baseline.json` fail-closed."""
    target = path if path is not None else DEFAULT_BASELINE_PATH
    raw = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Perf baseline JSON root must be an object")

    schema_version = _require_int(raw, "schema_version", minimum=1)
    if schema_version != 1:
        raise ValueError(f"Unsupported schema_version: {schema_version}")
    min_warmup = _require_int(raw, "min_warmup_iterations", minimum=MIN_WARMUP_ITERATIONS)
    min_samples = _require_int(raw, "min_measured_samples", minimum=MIN_MEASURED_SAMPLES)

    raw_ops = raw.get("operations")
    if not isinstance(raw_ops, dict) or not raw_ops:
        raise ValueError("operations must be a non-empty object")

    operations: dict[str, OperationSloSpec] = {}
    for op_name, entry in raw_ops.items():
        if not isinstance(op_name, str) or not op_name.strip() or not isinstance(entry, dict):
            raise ValueError(f"Invalid operation entry for {op_name!r}")
        category = entry.get("category")
        if category not in VALID_CATEGORIES:
            raise ValueError(
                f"{op_name}: category must be one of {VALID_CATEGORIES}, got {category!r}"
            )
        description = entry.get("description")
        if not isinstance(description, str) or not description.strip():
            raise ValueError(f"{op_name}: description must be a non-empty string")
        warmup_iters = _require_int(entry, "warmup_iterations", minimum=min_warmup)
        sample_count = _require_int(entry, "sample_count", minimum=min_samples)
        slo_p95 = _require_pos_float(entry, "slo_p95_ms")
        slo_p99 = _require_pos_float(entry, "slo_p99_ms")
        if slo_p95 > slo_p99:
            raise ValueError(f"{op_name}: slo_p95_ms ({slo_p95}) > slo_p99_ms ({slo_p99})")
        base_p50 = _require_pos_float(entry, "baseline_p50_ms")
        base_p95 = _require_pos_float(entry, "baseline_p95_ms")
        base_p99 = _require_pos_float(entry, "baseline_p99_ms")
        if not (base_p50 <= base_p95 <= base_p99):
            raise ValueError(f"{op_name}: baseline percentiles must satisfy p50 <= p95 <= p99")
        ratio = _require_pos_float(entry, "max_p95_regression_ratio")
        if ratio < 1.0:
            raise ValueError(f"{op_name}: max_p95_regression_ratio must be >= 1.0, got {ratio}")
        operations[op_name] = OperationSloSpec(
            operation=op_name,
            category=category,
            description=description.strip(),
            warmup_iterations=warmup_iters,
            sample_count=sample_count,
            slo_p95_ms=slo_p95,
            slo_p99_ms=slo_p99,
            baseline_p50_ms=base_p50,
            baseline_p95_ms=base_p95,
            baseline_p99_ms=base_p99,
            max_p95_regression_ratio=ratio,
        )

    return PerfBaselineCatalog(
        schema_version=schema_version,
        min_warmup_iterations=min_warmup,
        min_measured_samples=min_samples,
        operations=operations,
    )


async def run_async_benchmark(
    sample_fn: Callable[[int], Awaitable[float | None]],
    *,
    spec: OperationSloSpec,
    on_measured_phase_start: Callable[[], None] | None = None,
    on_measured_phase_end: Callable[[], None] | None = None,
) -> DispersionStats:
    """Execute explicit warm-up iterations then `>= 100` measured iterations."""
    if spec.warmup_iterations < MIN_WARMUP_ITERATIONS:
        raise ValueError(
            f"warmup_iterations must be >= {MIN_WARMUP_ITERATIONS}, got {spec.warmup_iterations}"
        )
    if spec.sample_count < MIN_MEASURED_SAMPLES:
        raise ValueError(f"sample_count must be >= {MIN_MEASURED_SAMPLES}, got {spec.sample_count}")

    for idx in range(spec.warmup_iterations):
        await sample_fn(idx)

    samples_ms: list[float] = []
    phase_started = False
    try:
        if on_measured_phase_start is not None:
            on_measured_phase_start()
        phase_started = True
        for offset in range(spec.sample_count):
            t0 = time.perf_counter()
            explicit_ms = await sample_fn(spec.warmup_iterations + offset)
            elapsed_ms = (
                (time.perf_counter() - t0) * 1000.0 if explicit_ms is None else float(explicit_ms)
            )
            samples_ms.append(elapsed_ms)
    finally:
        if phase_started and on_measured_phase_end is not None:
            on_measured_phase_end()

    return compute_dispersion_stats(samples_ms, warmup_count=spec.warmup_iterations)


def evaluate_slo_against_baseline(
    stats: DispersionStats,
    spec: OperationSloSpec,
) -> SloEvaluationResult:
    """Evaluate dispersion stats against absolute SLO bounds and baseline drift ratio."""
    violations: list[str] = []
    req_warmup = max(MIN_WARMUP_ITERATIONS, spec.warmup_iterations)
    req_samples = max(MIN_MEASURED_SAMPLES, spec.sample_count)
    if stats.warmup_count < req_warmup:
        violations.append(f"warmup_count={stats.warmup_count} < required {req_warmup}")
    if stats.sample_count < req_samples:
        violations.append(f"sample_count={stats.sample_count} < required {req_samples}")
    if stats.p95_ms > spec.slo_p95_ms:
        violations.append(f"p95_ms={stats.p95_ms:.3f} > slo_p95_ms={spec.slo_p95_ms:.3f}")
    if stats.p99_ms > spec.slo_p99_ms:
        violations.append(f"p99_ms={stats.p99_ms:.3f} > slo_p99_ms={spec.slo_p99_ms:.3f}")

    drift_limit_ms = spec.baseline_p95_ms * spec.max_p95_regression_ratio
    if stats.p95_ms > drift_limit_ms:
        violations.append(
            f"p95_ms={stats.p95_ms:.3f} > baseline_drift_limit_ms={drift_limit_ms:.3f} "
            f"({spec.baseline_p95_ms:.3f} * {spec.max_p95_regression_ratio:.2f})"
        )

    p95_delta_ms = stats.p95_ms - spec.baseline_p95_ms
    p95_ratio = stats.p95_ms / spec.baseline_p95_ms
    effective_limit = min(spec.slo_p95_ms, drift_limit_ms)
    return SloEvaluationResult(
        operation=spec.operation,
        category=spec.category,
        passed=not violations,
        stats=stats,
        spec=spec,
        p95_delta_ms=p95_delta_ms,
        p95_ratio_to_baseline=p95_ratio,
        effective_p95_limit_ms=effective_limit,
        violations=tuple(violations),
    )


def _resolve_git_sha() -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        return proc.stdout.strip() if proc.returncode == 0 else "unknown"
    except OSError:
        return "unknown"


def record_perf_report_entry(
    result: SloEvaluationResult,
    *,
    report_path: Path | None = None,
    metadata: dict[str, Any] | None = None,
) -> Path:
    """Atomically upsert an operation SLO result into the Nightly JSON report."""
    env_override = os.environ.get(PERF_REPORT_PATH_ENV, "").strip()
    target = (
        report_path
        if report_path is not None
        else (Path(env_override) if env_override else DEFAULT_REPORT_PATH)
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    lock_path = target.with_name(f"{target.name}.lock")
    with lock_path.open("a+", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        try:
            payload: dict[str, Any] = {}
            if target.is_file():
                try:
                    loaded = json.loads(target.read_text(encoding="utf-8"))
                    if isinstance(loaded, dict):
                        payload = loaded
                except (OSError, json.JSONDecodeError):
                    payload = {}
            ops_raw = payload.get("operations")
            operations: dict[str, Any] = dict(ops_raw) if isinstance(ops_raw, dict) else {}
            entry = result.to_dict()
            if metadata is not None:
                entry["metadata"] = dict(metadata)
            operations[result.operation] = entry
            out = {
                "schema_version": 1,
                "generated_at": datetime.now(UTC).isoformat(),
                "git_sha": _resolve_git_sha(),
                "operation_count": len(operations),
                "all_passed": all(
                    isinstance(v, dict) and bool(v.get("passed")) for v in operations.values()
                ),
                "operations": operations,
            }
            tmp_path = target.with_name(f".{target.name}.{os.getpid()}.tmp")
            tmp_path.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            os.replace(tmp_path, target)
        finally:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
    return target


def assert_slo_passed(result: SloEvaluationResult) -> None:
    """Emit structured `[PERF_SLO]` telemetry and assert zero SLO violations."""
    st = result.stats
    status = "PASS" if result.passed else "FAIL"
    sys.stdout.write(
        f"[PERF_SLO] op={result.operation} category={result.category} status={status} "
        f"warmup={st.warmup_count} n={st.sample_count} "
        f"p50_ms={st.p50_ms:.3f} p95_ms={st.p95_ms:.3f} p99_ms={st.p99_ms:.3f} "
        f"iqr_ms={st.iqr_ms:.3f} stddev_ms={st.stddev_ms:.3f} "
        f"ratio={result.p95_ratio_to_baseline:.2f}x "
        f"limit_p95_ms={result.effective_p95_limit_ms:.3f}\n"
    )
    assert result.passed, f"Perf SLO failed for {result.operation}: {'; '.join(result.violations)}"
