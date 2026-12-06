"""Fail-closed Playwright E2E shard runner with per-shard isolation and completeness checks."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.changes import normalize_rel_posix_path
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.gate_runner import _format_excerpt, _run_subprocess_with_timeout
from scripts.agent_check_lib.runner_exec import CommandResult

DEFAULT_E2E_REL = "apps/web/e2e"
DEFAULT_SHARDS_VERDICT_REL = Path(".agent_check/e2e_shards_verdict.json")
MAX_EXCERPT_CHARS = 800
_FAILED_STATUSES = frozenset({"unexpected", "failed", "timedOut", "interrupted"})
ShardRunnerFn = Callable[[list[str], Path, dict[str, str], int], CommandResult]


@dataclass(frozen=True, slots=True)
class ShardRunResult:
    """Captured execution and JSON report outcome for a single Playwright shard."""

    shard_index: int
    specs: list[str]
    command: list[str]
    exit_code: int
    passed: bool
    duration_s: float
    timed_out: bool = False
    report_path: str = ""
    executed_specs: list[str] = field(default_factory=list)
    failed_tests: list[str] = field(default_factory=list)
    excerpt: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize shard outcome into a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PlaywrightShardsVerdict:
    """Machine-readable verdict verifying full Playwright spec coverage across shards."""

    schema_version: int
    passed: bool
    shard_count: int
    concurrency: int
    expected_specs: list[str]
    executed_specs: list[str]
    missing_specs: list[str]
    shards: tuple[ShardRunResult, ...]
    verdict_path: str
    failure_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize full shards verdict into a JSON-compatible dictionary."""
        return {**asdict(self), "shards": [s.to_dict() for s in self.shards]}


def _write_verdict_atomic(verdict: PlaywrightShardsVerdict, verdict_path: Path) -> Path:
    verdict_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=verdict_path.parent, prefix=".e2e_verdict_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(verdict.to_dict(), indent=2) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, verdict_path)
    except Exception:
        Path(tmp).unlink(missing_ok=True)
        raise
    return verdict_path


def _resolve_scope(root: Path, e2e_root: Path, raw_scope: str) -> set[Path]:
    norm = raw_scope.replace("\\", "/").strip()
    if not norm:
        raise ValueError("Empty Playwright spec scope is not allowed.")
    if any(ch in norm for ch in "*?["):
        base = root if norm.startswith(f"{DEFAULT_E2E_REL}/") else e2e_root
        return {
            c.resolve()
            for c in base.glob(norm)
            if c.is_file() and c.name.endswith(".spec.ts") and c.resolve().is_relative_to(e2e_root)
        }
    p = Path(norm)
    in_root = (
        norm == DEFAULT_E2E_REL or norm.startswith(f"{DEFAULT_E2E_REL}/") or (root / norm).exists()
    )
    target = p if p.is_absolute() else (root / norm if in_root else e2e_root / norm)
    if not target.exists():
        raise FileNotFoundError(f"Missing Playwright spec path: {raw_scope}")
    if not (res := target.resolve()).is_relative_to(e2e_root):
        raise ValueError(f"Spec scope outside {DEFAULT_E2E_REL}: {raw_scope}")
    if res.is_dir():
        return {f.resolve() for f in res.rglob("*.spec.ts") if f.is_file()}
    if not res.name.endswith(".spec.ts"):
        raise ValueError(f"Expected a .spec.ts file, got: {raw_scope}")
    return {res}


def discover_playwright_specs(repo_root: Path, scopes: list[str] | None = None) -> list[str]:
    """Discover sorted repo-relative `.spec.ts` files under `apps/web/e2e/`."""
    root = repo_root.resolve()
    e2e_root = (root / DEFAULT_E2E_REL).resolve()
    if not e2e_root.is_dir():
        raise ValueError(f"Playwright E2E directory missing: {e2e_root}")
    found = (
        {p.resolve() for p in e2e_root.rglob("*.spec.ts") if p.is_file()}
        if not scopes
        else {p for s in scopes for p in _resolve_scope(root, e2e_root, s)}
    )
    specs = sorted(p.relative_to(root).as_posix() for p in found)
    if not specs:
        raise ValueError("No Playwright .spec.ts files discovered.")
    return specs


def partition_specs_deterministically(specs: list[str], shard_count: int) -> list[list[str]]:
    """Partition `specs` across up to `shard_count` buckets via balanced round-robin."""
    if shard_count < 1:
        raise ValueError(f"shard_count must be >= 1, got {shard_count}")
    buckets: list[list[str]] = [[] for _ in range(shard_count)]
    for idx, spec in enumerate(specs):
        buckets[idx % shard_count].append(spec)
    return [b for b in buckets if b]


def _normalize_spec_rel(raw_file: str, e2e_root_rel: str) -> str:
    clean_root = e2e_root_rel.strip("/")
    norm = normalize_rel_posix_path(raw_file)
    marker = f"{clean_root}/"
    if marker in norm:
        return norm[norm.index(marker) :]
    leaf = f"{Path(clean_root).name}/"
    return f"{clean_root}/{norm[len(leaf) :]}" if norm.startswith(leaf) else f"{marker}{norm}"


def _walk_suites(
    suites: list[Any], inherited: str | None, e2e_rel: str, executed: set[str], failed: list[str]
) -> None:
    for suite in (s for s in suites if isinstance(s, dict)):
        suite_file = suite["file"] if isinstance(suite.get("file"), str) else inherited
        for spec in (sp for sp in (suite.get("specs") or ()) if isinstance(sp, dict)):
            spec_file = spec["file"] if isinstance(spec.get("file"), str) else suite_file
            norm = (
                _normalize_spec_rel(spec_file, e2e_rel) if spec_file and spec_file.strip() else ""
            )
            tests = [t for t in (spec.get("tests") or ()) if isinstance(t, dict)]
            results = [r for t in tests if isinstance(t.get("results"), list) for r in t["results"]]
            if results and norm:
                executed.add(norm)
            has_fail = (
                spec.get("ok") is False
                or any(isinstance(r, dict) and r.get("status") in _FAILED_STATUSES for r in results)
                or any(t.get("status") in _FAILED_STATUSES for t in tests)
            )
            if has_fail:
                failed.append(f"{norm or '<unknown>'}::{spec.get('title', '<unknown>')}")
        if isinstance(nested := suite.get("suites"), list):
            _walk_suites(nested, suite_file, e2e_rel, executed, failed)


def _parse_report(report: dict[str, Any], e2e_rel: str) -> tuple[set[str], list[str]]:
    if not isinstance(report, dict) or not isinstance(report.get("suites"), list):
        raise ValueError("Malformed Playwright JSON report: missing 'suites' list.")
    executed: set[str] = set()
    errs = report.get("errors")
    failed = [f"report-error: {str(e)[:120]}" for e in errs] if isinstance(errs, list) else []
    _walk_suites(report["suites"], None, e2e_rel, executed, failed)
    return executed, failed


def extract_executed_specs_from_report(
    report_data: dict[str, Any], *, e2e_root_rel: str = DEFAULT_E2E_REL
) -> set[str]:
    """Extract normalized spec paths with `>= 1` executed test result from Playwright JSON."""
    return _parse_report(report_data, e2e_root_rel)[0]


def extract_failed_tests_from_report(
    report_data: dict[str, Any], *, e2e_root_rel: str = DEFAULT_E2E_REL
) -> list[str]:
    """Return failing or timed-out test labels (plus top-level report errors) from JSON."""
    return _parse_report(report_data, e2e_root_rel)[1]


def _read_report(path: Path, timed_out: bool, code: int) -> tuple[list[str], list[str], bool]:
    if timed_out or code == 127 or not path.is_file():
        return [], [], False
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
        exec_set, failed_tests = _parse_report(parsed, DEFAULT_E2E_REL)
        return sorted(exec_set), failed_tests, True
    except (OSError, json.JSONDecodeError, ValueError, TypeError):
        return [], [], False


def run_playwright_shards(
    env_info: ToolchainEnv,
    *,
    scopes: list[str] | None = None,
    shard_count: int = 4,
    concurrency: int = 1,
    shard_timeout_s: int = 600,
    base_web_port: int = 3101,
    base_api_port: int = 8100,
    use_native_shard: bool = False,
    verdict_path: Path | None = None,
    runner: ShardRunnerFn | None = None,
) -> PlaywrightShardsVerdict:
    """Execute Playwright specs across isolated shards and enforce completeness."""
    if shard_count < 1 or concurrency < 1 or shard_timeout_s < 1:
        raise ValueError("shard_count, concurrency, and shard_timeout_s must all be >= 1.")
    root = env_info.repo_root
    target_verdict = verdict_path or (root / DEFAULT_SHARDS_VERDICT_REL)
    expected_specs = discover_playwright_specs(root, scopes)
    parts: list[list[str]] = [[] for _ in range(shard_count)] if use_native_shard else []
    if not use_native_shard:
        parts = partition_specs_deterministically(expected_specs, shard_count)
    base_env, active_runner = env_info.subprocess_env(), runner or _run_subprocess_with_timeout
    (web_dir := root / "apps" / "web").mkdir(parents=True, exist_ok=True)
    pw_prefix = (env_info.pnpm_bin, "--filter", "@orcia/web", "exec", "playwright", "test")
    scoped_args = [s.removeprefix("apps/web/") for s in expected_specs] if scopes else []

    def _run_idx(idx: int, specs: list[str]) -> ShardRunResult:
        out_name = f"playwright-results-shard-{idx}.json"
        (report_path := web_dir / out_name).unlink(missing_ok=True)
        s_env = {
            **base_env,
            "ORCIA_E2E_WEB_PORT": str(base_web_port + idx),
            "ORCIA_E2E_API_PORT": str(base_api_port + idx),
            "ORCIA_E2E_STATE_FILE": f".orcia-run/e2e-stack-state-shard-{idx}.json",
            "PLAYWRIGHT_JSON_OUTPUT_NAME": out_name,
        }
        s_args = [*scoped_args, f"--shard={idx + 1}/{len(parts)}"] if use_native_shard else []
        if not use_native_shard:
            s_args = [s.removeprefix("apps/web/") for s in specs]
        cmd = [*pw_prefix, *s_args, "--retries=0", "--reporter=json"]
        t0, timed_out, exit_code, excerpt = time.monotonic(), False, 0, ""
        try:
            res = active_runner(cmd, root, s_env, shard_timeout_s)
            exit_code = res.returncode
            excerpt = _format_excerpt(res.stdout, res.stderr) if exit_code != 0 else ""
        except subprocess.TimeoutExpired as exc:
            timed_out, exit_code = True, 124
            excerpt = _format_excerpt(exc.output, exc.stderr) or f"Timeout ({shard_timeout_s}s)"
        except FileNotFoundError as exc:
            exit_code, excerpt = 127, str(exc)[:MAX_EXCERPT_CHARS]
        exec_specs, failed_tests, report_ok = _read_report(report_path, timed_out, exit_code)
        if not report_ok and not timed_out and exit_code != 127 and not excerpt:
            excerpt = f"Missing or malformed Playwright JSON report: {report_path}"
        ok = exit_code == 0 and not timed_out and report_ok and not failed_tests
        return ShardRunResult(
            idx,
            specs,
            cmd,
            exit_code,
            ok,
            round(time.monotonic() - t0, 4),
            timed_out,
            str(report_path),
            exec_specs,
            failed_tests,
            excerpt[:MAX_EXCERPT_CHARS],
        )

    with ThreadPoolExecutor(max_workers=min(concurrency, len(parts))) as pool:
        results = sorted(pool.map(_run_idx, range(len(parts)), parts), key=lambda r: r.shard_index)
    executed_all = sorted({spec for res in results for spec in res.executed_specs})
    missing_specs = sorted(set(expected_specs) - set(executed_all))
    passed = all(r.passed for r in results) and not missing_specs and bool(expected_specs)
    reason = f"Missing executed specs: {', '.join(missing_specs)}" if missing_specs else None
    if not passed and reason is None:
        reason = "One or more Playwright shards failed or timed out."
    verdict = PlaywrightShardsVerdict(
        1,
        passed,
        len(parts),
        concurrency,
        expected_specs,
        executed_all,
        missing_specs,
        tuple(results),
        str(target_verdict),
        reason,
    )
    _write_verdict_atomic(verdict, target_verdict)
    return verdict
