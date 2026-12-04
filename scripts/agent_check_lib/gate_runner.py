"""Independent zero-trust deterministic gate runner for post-worker and pre-merge checks."""

from __future__ import annotations

import contextlib
import json
import os
import signal
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.changes import detect_changed_files
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.runner_exec import CommandResult

DEFAULT_VERDICT_REL = Path(".agent_check/gate_verdict.json")
MAX_EXCERPT_CHARS = 800
VALID_GATE_PROFILES: frozenset[str] = frozenset({"post-worker", "post-fixer", "pre-merge"})
_FULL_MYPY_PKGS = ("packages/orcia-core", "packages/orcia-connectors", "apps/api", "apps/worker")
GateRunnerFn = Callable[[list[str], Path, dict[str, str], int], CommandResult]


@dataclass(frozen=True, slots=True)
class GateCheckSpec:
    """Single deterministic check to execute inside the gate runner."""

    name: str
    command: list[str]
    required_path: Path | None = None
    timeout_s: int = 120


@dataclass(frozen=True, slots=True)
class GateCheckResult:
    """Recorded execution outcome for a single deterministic gate check."""

    name: str
    command: list[str]
    exit_code: int
    passed: bool
    duration_s: float
    timed_out: bool = False
    missing: bool = False
    excerpt: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize check result into a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class GateVerdict:
    """Machine-readable verdict emitted independently of worker self-reports."""

    schema_version: int
    profile: str
    passed: bool
    worker_claim_passed: bool | None
    worker_claim_contradicted: bool
    checks: tuple[GateCheckResult, ...]
    verdict_path: str
    failure_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize full gate verdict into a JSON-compatible dictionary."""
        return {**asdict(self), "checks": [chk.to_dict() for chk in self.checks]}


def write_verdict_json(verdict: GateVerdict, verdict_path: Path) -> Path:
    """Atomically persist `verdict` as JSON using a sibling temp file + `os.replace`."""
    verdict_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=verdict_path.parent, prefix=".verdict_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(verdict.to_dict(), handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, verdict_path)
    except Exception:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return verdict_path


def _norm_rel(path_str: str) -> str:
    return path_str.replace("\\", "/").lstrip("./")


def should_trigger_site_check(touched_files: list[str]) -> bool:
    """Return True iff any touched file impacts capabilities, spine, or web/API routes."""
    return any(
        rel.startswith("docs/product/capabilities")
        or rel.endswith("ARCHITECTURE-SPINE.md")
        or rel.startswith("apps/web/src/routes/")
        or rel == "apps/web/src/router.tsx"
        or rel.startswith("apps/api/src/orcia_api/routers/")
        for rel in (_norm_rel(raw) for raw in touched_files)
    )


def extract_worker_claim_passed(worker_finish: dict[str, Any] | None) -> bool | None:
    """Extract worker narrative claim solely for contradiction telemetry."""
    if not isinstance(worker_finish, dict):
        return None
    if isinstance(raw_passed := worker_finish.get("passed"), bool):
        return raw_passed
    if isinstance(raw_status := worker_finish.get("status"), str):
        norm = raw_status.strip().lower()
        if norm in {"pass", "passed", "success", "succeeded", "ok", "green"}:
            return True
        return False if norm in {"fail", "failed", "failure", "error", "red"} else None
    return None


def _has_changed_python_sources(touched_files: list[str]) -> bool:
    return any(
        r.endswith(".py") and r.startswith(("packages/", "apps/", "scripts/"))
        for r in (_norm_rel(f) for f in touched_files)
    )


def _resolve_gate_mypy_targets(
    root: Path, profile: str, touched_files: list[str], extra_mypy_targets: list[str] | None
) -> list[str]:
    is_pre = profile == "pre-merge"
    targets = {pkg for pkg in _FULL_MYPY_PKGS if is_pre and (root / pkg).is_dir()}
    prefixes = ("scripts/", "tests/") if is_pre else ("packages/", "apps/", "scripts/", "tests/")
    for raw in touched_files:
        rel = _norm_rel(raw)
        if not rel.endswith(".py") or not (root / rel).is_file():
            continue
        pkg = next(
            (p for p in _FULL_MYPY_PKGS if rel.startswith(f"{p}/") and (root / p).is_dir()), None
        )
        if profile != "pre-merge" and pkg is not None:
            targets.add(pkg)
        elif rel.startswith(prefixes):
            targets.add(rel)
    targets.update(c for extra in (extra_mypy_targets or ()) if (c := _norm_rel(extra)))
    return sorted(targets)


def build_gate_plan(
    env_info: ToolchainEnv,
    *,
    profile: str,
    touched_files: list[str],
    coverage_xml_path: Path | None = None,
    extra_mypy_targets: list[str] | None = None,
    timeout_s: int = 120,
) -> list[GateCheckSpec]:
    """Build deterministic gate execution plan for `post-worker`, `post-fixer`, or `pre-merge`."""
    if profile not in VALID_GATE_PROFILES:
        raise ValueError(f"Unsupported gate profile: {profile!r}")
    root, py, ruff = env_info.repo_root, str(env_info.python_bin), str(env_info.ruff_bin)
    flags = ("--no-cov", "-q", "--tb=short")
    eng = "tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py"
    state = "tests/unit/test_integration_no_manual_app_state_audit.py"
    items: list[tuple[str, list[str], Path | None]] = [
        ("ruff-check", [ruff, "check", "."], env_info.ruff_bin),
        ("ruff-format", [ruff, "format", "--check", "."], env_info.ruff_bin),
        ("lint-tests", [py, "scripts/lint_tests.py"], root / "scripts/lint_tests.py"),
        ("english-dev-audit", [py, "-m", "pytest", eng, *flags], root / eng),
        ("no-manual-app-state-audit", [py, "-m", "pytest", state, *flags], root / state),
    ]
    if mypy_targets := _resolve_gate_mypy_targets(root, profile, touched_files, extra_mypy_targets):
        mypy_spec = ("mypy", [str(env_info.mypy_bin), "--strict", *mypy_targets], env_info.mypy_bin)
        items.insert(2, mypy_spec)
    if profile == "pre-merge" or should_trigger_site_check(touched_files):
        items.append(("site-check", [env_info.pnpm_bin, "site:check"], None))
    if profile == "pre-merge" and _has_changed_python_sources(touched_files) and coverage_xml_path:
        cov_rel = "scripts/agent_check_lib/coverage_gate.py"
        cov_args = [py, cov_rel, "--xml", str(coverage_xml_path), "--mode", "enforce"]
        dc_args = [py, "-m", "diff_cover.diff_cover_tool", str(coverage_xml_path)]
        items.append(("coverage-gate", [*cov_args, "--fail-on-missing"], root / cov_rel))
        items.append(("diff-cover", [*dc_args, "--compare-branch=main", "--fail-under=80"], None))
    return [GateCheckSpec(name, cmd, req, timeout_s) for name, cmd, req in items]


def _run_subprocess_with_timeout(
    cmd: list[str], cwd: Path, env: dict[str, str], timeout_s: int
) -> CommandResult:
    pipe = subprocess.PIPE
    proc = subprocess.Popen(
        cmd, cwd=cwd, env=env, stdout=pipe, stderr=pipe, text=True, start_new_session=True
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired as exc:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            stdout, stderr = proc.communicate(timeout=2)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            stdout, stderr = proc.communicate()
        raise subprocess.TimeoutExpired(cmd, timeout_s, output=stdout, stderr=stderr) from exc
    return CommandResult(returncode=proc.returncode or 0, stdout=stdout, stderr=stderr)


def _format_excerpt(stdout: str | bytes | None, stderr: str | bytes | None) -> str:
    raw = [
        c.decode("utf-8", errors="replace") if isinstance(c, bytes) else c
        for c in (stdout, stderr)
        if c
    ]
    return "\n".join(raw).strip()[:MAX_EXCERPT_CHARS]


def _execute_spec(
    spec: GateCheckSpec, root: Path, sub_env: dict[str, str], runner: GateRunnerFn
) -> GateCheckResult:
    t0 = time.monotonic()

    def _mk(
        code: int, *, ok: bool = False, to: bool = False, mis: bool = False, msg: str = ""
    ) -> GateCheckResult:
        return GateCheckResult(
            spec.name,
            list(spec.command),
            code,
            ok,
            round(time.monotonic() - t0, 4),
            to,
            mis,
            msg[:MAX_EXCERPT_CHARS],
        )

    if spec.required_path is not None and not spec.required_path.exists():
        return _mk(127, mis=True, msg=f"Missing required path: {spec.required_path}")
    try:
        res = runner(list(spec.command), root, sub_env, spec.timeout_s)
        msg = "" if res.returncode == 0 else _format_excerpt(res.stdout, res.stderr)
        return _mk(res.returncode, ok=res.returncode == 0, msg=msg)
    except subprocess.TimeoutExpired as exc:
        msg = _format_excerpt(exc.output, exc.stderr) or f"Timed out after {spec.timeout_s}s"
        return _mk(124, to=True, msg=msg)
    except FileNotFoundError as exc:
        return _mk(127, mis=True, msg=str(exc))


def run_deterministic_gates(
    env_info: ToolchainEnv,
    *,
    profile: str = "post-worker",
    touched_files: list[str] | None = None,
    worker_finish: dict[str, Any] | None = None,
    verdict_path: Path | None = None,
    coverage_xml_path: Path | None = None,
    extra_mypy_targets: list[str] | None = None,
    timeout_s: int = 120,
    runner: GateRunnerFn | None = None,
) -> GateVerdict:
    """Execute deterministic gate checks independently of worker claims and write verdict JSON."""
    root = env_info.repo_root
    target_verdict = verdict_path if verdict_path is not None else (root / DEFAULT_VERDICT_REL)
    files = touched_files if touched_files is not None else detect_changed_files(root)
    specs = build_gate_plan(
        env_info,
        profile=profile,
        touched_files=files,
        coverage_xml_path=coverage_xml_path,
        extra_mypy_targets=extra_mypy_targets,
        timeout_s=timeout_s,
    )
    sub_env, active_runner = env_info.subprocess_env(), runner or _run_subprocess_with_timeout
    results = [_execute_spec(spec, root, sub_env, active_runner) for spec in specs]

    failure_reason: str | None = None
    if profile == "pre-merge" and _has_changed_python_sources(files):
        if coverage_xml_path is None:
            failure_reason = "Missing coverage XML path for pre-merge profile"
            results.append(
                GateCheckResult("coverage-gate", [], 1, False, 0.0, False, True, failure_reason)
            )
        elif not coverage_xml_path.is_file():
            failure_reason = f"Missing coverage XML file at {coverage_xml_path}"

    passed = all(r.passed for r in results) and failure_reason is None
    claim = extract_worker_claim_passed(worker_finish)
    verdict = GateVerdict(
        1,
        profile,
        passed,
        claim,
        claim is True and not passed,
        tuple(results),
        str(target_verdict),
        failure_reason,
    )
    write_verdict_json(verdict, target_verdict)
    return verdict
