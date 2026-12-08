"""Independent zero-trust deterministic gate runner for post-worker and pre-merge checks."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from scripts.agent_check_lib import gate_contracts as _gate_contracts
from scripts.agent_check_lib.bounded_exec import DEFAULT_KILL_GRACE_S, run_bounded_command
from scripts.agent_check_lib.changes import detect_changed_files
from scripts.agent_check_lib.coverage_gate import (
    _resolve_branch_touched_files,
    build_diff_cover_patch,
)
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.fixer_guard import evaluate_gate_fixer_guard
from scripts.agent_check_lib.guardrails_config import load_guardrails_config
from scripts.agent_check_lib.runner_exec import CommandResult

SPINE_SCRIPT_REL = _gate_contracts.SPINE_SCRIPT_REL
SPINE_WORKSPACE_REL = _gate_contracts.SPINE_WORKSPACE_REL
_norm_rel = _gate_contracts._norm_rel
should_trigger_site_check = _gate_contracts.should_trigger_site_check
validate_gate_result = _gate_contracts.validate_gate_result

DEFAULT_VERDICT_REL = Path(".agent_check/gate_verdict.json")
MAX_EXCERPT_CHARS = 800
VALID_GATE_PROFILES: frozenset[str] = frozenset({"post-worker", "post-fixer", "pre-merge"})
_FULL_MYPY_PKGS = ("packages/orcia-core", "packages/orcia-connectors", "apps/api", "apps/worker")
_PRE_MERGE_OPTIONAL_SCRIPTS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("rules-lint", "scripts/check_agent_rules.py", ()),
    ("governance-lint", "scripts/lint_agent_governance.py", ()),
    ("fixture-index", "scripts/generate_test_fixture_index.py", ("--check",)),
    ("implementation-docs", "scripts/check_implementation_docs.py", ()),
    ("openapi-check", "scripts/export_openapi.py", ("--check",)),
    ("vitest-openapi-mocks", "scripts/generate_vitest_openapi_mocks.py", ("--check",)),
)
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
    fixer_guard: dict[str, Any] | None = None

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


def _resolve_pre_merge_coverage_inputs(
    root: Path,
    touched_files: list[str],
    coverage_xml_path: Path | None,
    *,
    base_rev: str | None = None,
) -> tuple[bool, Path | None, Path]:
    """Resolve `(has_py_changes, effective_cov_xml, patch_path)` identically for plan & run."""
    patch = root / ".agent_check" / "diff_cover.patch"
    has_py = (
        build_diff_cover_patch(root, out_path=patch, base_rev=base_rev)
        if (root / ".git").exists()
        else _has_changed_python_sources(touched_files)
    )
    default_xml = root / ".agent_check" / "coverage.xml"
    eff_xml = (
        default_xml if coverage_xml_path is None and default_xml.is_file() else coverage_xml_path
    )
    return has_py, eff_xml, patch


def _build_gate_plan_impl(
    env_info: ToolchainEnv,
    *,
    profile: str,
    touched_files: list[str],
    coverage_xml_path: Path | None = None,
    extra_mypy_targets: list[str] | None = None,
    timeout_s: int = 120,
    base_rev: str | None = None,
    skip_docs_site: bool = False,
) -> tuple[list[GateCheckSpec], bool, Path | None]:
    if profile not in VALID_GATE_PROFILES:
        raise ValueError(f"Unsupported gate profile: {profile!r}")
    root, py, ruff = env_info.repo_root, str(env_info.python_bin), str(env_info.ruff_bin)
    cfg = load_guardrails_config(root)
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
    if not skip_docs_site and (profile == "pre-merge" or should_trigger_site_check(touched_files)):
        items.append(("site-check", [env_info.pnpm_bin, "site:check"], None))
    has_py_changes, effective_cov_xml = False, coverage_xml_path
    if profile == "pre-merge":
        items.append(("lint-imports", [str(env_info.lint_imports_bin)], env_info.lint_imports_bin))
        if (root / SPINE_SCRIPT_REL).is_file() and (root / SPINE_WORKSPACE_REL).is_dir():
            spine_cmd = [py, SPINE_SCRIPT_REL, "--workspace", SPINE_WORKSPACE_REL]
            items.append(("lint-spine", spine_cmd, root / SPINE_SCRIPT_REL))
        for gate_name, script_rel, extra in _PRE_MERGE_OPTIONAL_SCRIPTS:
            if skip_docs_site and gate_name == "implementation-docs":
                continue
            if (script_path := root / script_rel).is_file():
                items.append((gate_name, [py, script_rel, *extra], script_path))
        has_py_changes, effective_cov_xml, patch_path = _resolve_pre_merge_coverage_inputs(
            root, touched_files, coverage_xml_path, base_rev=base_rev
        )
        if has_py_changes and effective_cov_xml is not None:
            cov_rel = "scripts/agent_check_lib/coverage_gate.py"
            cov_args = [py, cov_rel, "--xml", str(effective_cov_xml), "--mode", "enforce"]
            if (root / ".git").exists():
                cov_args.extend(["--touched-only", "--repo-root", str(root)])
                if base_rev is not None and base_rev.strip():
                    cov_args.extend(["--base-rev", base_rev.strip()])
            if touched_files:
                cov_args.extend(["--touched-files", *touched_files])
            dc_args = [
                py,
                "-m",
                "diff_cover.diff_cover_tool",
                str(effective_cov_xml),
                "--diff-file",
                str(patch_path),
                f"--fail-under={cfg.diff_cover_min}",
            ]
            items.append(("coverage-gate", [*cov_args, "--fail-on-missing"], root / cov_rel))
            items.append(("diff-cover", dc_args, None))
    specs = [GateCheckSpec(n, c, r, timeout_s) for n, c, r in items]
    return specs, has_py_changes, effective_cov_xml


def build_gate_plan(
    env_info: ToolchainEnv,
    *,
    profile: str,
    touched_files: list[str],
    coverage_xml_path: Path | None = None,
    extra_mypy_targets: list[str] | None = None,
    timeout_s: int = 120,
    base_rev: str | None = None,
    skip_docs_site: bool = False,
) -> list[GateCheckSpec]:
    """Build deterministic gate execution plan for `post-worker`, `post-fixer`, or `pre-merge`."""
    specs, _has_py, _eff_xml = _build_gate_plan_impl(
        env_info,
        profile=profile,
        touched_files=touched_files,
        coverage_xml_path=coverage_xml_path,
        extra_mypy_targets=extra_mypy_targets,
        timeout_s=timeout_s,
        base_rev=base_rev,
        skip_docs_site=skip_docs_site,
    )
    return specs


def _run_subprocess_with_timeout(
    cmd: list[str], cwd: Path, env: dict[str, str], timeout_s: int
) -> CommandResult:
    res = run_bounded_command(
        cmd,
        cwd,
        env,
        label=Path(cmd[0]).name if cmd else "gate",
        timeout_s=timeout_s,
        kill_grace_s=DEFAULT_KILL_GRACE_S,
        repo_root=cwd,
    )
    if res.timed_out:
        raise subprocess.TimeoutExpired(cmd, timeout_s, output=res.stdout, stderr=res.stderr)
    return CommandResult(
        returncode=res.returncode,
        stdout=res.stdout,
        stderr=res.stderr,
        timed_out=res.timed_out,
        log_path=res.log_path,
    )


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
        raw_res = runner(list(spec.command), root, sub_env, spec.timeout_s)
        res = validate_gate_result(spec.name, raw_res)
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
    base_rev: str | None = None,
    skip_docs_site: bool = False,
    story_id: str | None = None,
) -> GateVerdict:
    """Execute deterministic gate checks independently of worker claims and write verdict JSON."""
    root = env_info.repo_root
    target_verdict = verdict_path if verdict_path is not None else (root / DEFAULT_VERDICT_REL)
    if touched_files is not None:
        files = touched_files
    elif base_rev is not None and base_rev.strip() and (root / ".git").exists():
        files = _resolve_branch_touched_files(root, base_rev=base_rev)
    else:
        files = detect_changed_files(root)
    specs, has_py_changes, effective_cov_xml = _build_gate_plan_impl(
        env_info,
        profile=profile,
        touched_files=files,
        coverage_xml_path=coverage_xml_path,
        extra_mypy_targets=extra_mypy_targets,
        timeout_s=timeout_s,
        base_rev=base_rev,
        skip_docs_site=skip_docs_site,
    )
    sub_env, active_runner = env_info.subprocess_env(), runner or _run_subprocess_with_timeout
    results = [_execute_spec(spec, root, sub_env, active_runner) for spec in specs]

    failure_reason: str | None = None
    if profile == "pre-merge" and has_py_changes:
        if effective_cov_xml is None:
            failure_reason = "Missing coverage XML path for pre-merge profile"
            results.append(
                GateCheckResult("coverage-gate", [], 1, False, 0.0, False, True, failure_reason)
            )
        elif not effective_cov_xml.is_file():
            failure_reason = f"Missing coverage XML file at {effective_cov_xml}"
    fg: dict[str, Any] | None = None
    if story_id and story_id.strip() and profile in {"post-worker", "post-fixer"}:
        fg, fg_reason = evaluate_gate_fixer_guard(
            root, story_id, profile=profile, checks_passed=all(r.passed for r in results)
        )
        failure_reason = failure_reason or fg_reason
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
        fg,
    )
    write_verdict_json(verdict, target_verdict)
    return verdict
