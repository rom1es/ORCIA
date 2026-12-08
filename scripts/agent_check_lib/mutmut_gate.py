"""Fail-closed `mutmut` mutation testing runner and gate for ORCIA monorepo packages."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from scripts.agent_check_lib._mutmut_ephemeral import (
    load_baseline_survivors,
    load_pkg_mutmut_config,
    stage_ephemeral_workspace,
    write_survivors_report,
)
from scripts.agent_check_lib.env import resolve_repo_root, resolve_venv_dir

_STATUS_TO_FIELD: dict[str, str] = {
    "killed": "killed",
    "survived": "survived",
    "suspicious": "suspicious",
    "timeout": "timeout",
    "no tests": "no_tests",
    "skipped": "skipped",
    "not checked": "not_checked",
    "caught by type check": "caught_by_type_check",
    "segfault": "segfault",
    "check was interrupted by user": "interrupted",
}


@dataclass(frozen=True, slots=True)
class MutmutSummary:
    """Aggregated mutant status counts parsed from `mutmut results --all true`."""

    killed: int = 0
    survived: int = 0
    suspicious: int = 0
    timeout: int = 0
    no_tests: int = 0
    skipped: int = 0
    not_checked: int = 0
    caught_by_type_check: int = 0
    segfault: int = 0
    interrupted: int = 0

    @property
    def evaluated(self) -> int:
        """Count of decisively evaluated mutants (`killed + survived`)."""
        return self.killed + self.survived

    @property
    def total(self) -> int:
        """Total mutant outcomes recorded."""
        return (
            self.killed
            + self.survived
            + self.suspicious
            + self.timeout
            + self.no_tests
            + self.skipped
            + self.not_checked
            + self.caught_by_type_check
            + self.segfault
            + self.interrupted
        )

    @property
    def score_percent(self) -> float:
        """Mutation kill percentage over `killed + survived` (`0.0` if none)."""
        if self.evaluated == 0:
            return 0.0
        return (100.0 * self.killed) / self.evaluated


def parse_mutmut_entries(stdout: str) -> list[tuple[str, str]]:
    """Parse `(mutant_name, normalized_status)` pairs from `mutmut results --all true`."""
    entries: list[tuple[str, str]] = []
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line or ":" not in line:
            continue
        name, status = line.rsplit(":", 1)
        entries.append((name.strip(), status.strip().lower()))
    return entries


def parse_mutmut_results(stdout: str) -> MutmutSummary:
    """Parse `mutmut results --all true` output into a `MutmutSummary`.

    Unknown statuses are folded into `suspicious` so parsing fails closed.
    """
    counts: dict[str, int] = dict.fromkeys(_STATUS_TO_FIELD.values(), 0)
    for _name, normalized in parse_mutmut_entries(stdout):
        field_name = _STATUS_TO_FIELD.get(normalized, "suspicious")
        counts[field_name] += 1
    return MutmutSummary(**counts)


def extract_mutmut_survivors(stdout: str) -> list[str]:
    """Return sorted surviving mutant names from `mutmut results --all true` output."""
    return sorted(name for name, status in parse_mutmut_entries(stdout) if status == "survived")


def evaluate_mutmut_gate(
    summary: MutmutSummary,
    *,
    min_score: float | None = None,
) -> tuple[bool, list[str]]:
    """Fail closed if `suspicious > 0`, `killed + survived == 0`, or below `min_score`."""
    reasons: list[str] = []
    if summary.suspicious > 0:
        reasons.append(f"suspicious mutants > 0 ({summary.suspicious})")
    if summary.evaluated == 0:
        reasons.append("no evaluated mutants (killed + survived == 0)")
    if min_score is not None and summary.score_percent < min_score:
        reasons.append(f"mutation score {summary.score_percent:.1f}% < required {min_score:.1f}%")
    return (not reasons), reasons


def _default_run_cmd(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)


def _cleanup_mutants_dir(pkg_dir: Path) -> None:
    mutants_dir = pkg_dir / "mutants"
    if mutants_dir.exists():
        shutil.rmtree(mutants_dir, ignore_errors=True)


def _resolve_optional_path(repo_root: Path, path: Path | None) -> Path | None:
    if path is None:
        return None
    return path if path.is_absolute() else (repo_root / path)


def run_mutmut_gate(
    repo_root: Path,
    *,
    package_dir: str,
    targets: list[str] | None = None,
    only_mutate: list[str] | None = None,
    test_paths: list[str] | None = None,
    write_survivors: Path | None = None,
    baseline_survivors: Path | None = None,
    max_children: int | None = None,
    min_score: float | None = None,
    keep_mutants: bool = False,
    run_cmd_fn: Callable[[list[str], Path], subprocess.CompletedProcess[str]] = _default_run_cmd,
) -> int:
    """Execute `mutmut run` + `mutmut results --all true` and enforce fail-closed checks."""
    pkg_dir = (repo_root / package_dir).resolve()
    if not (pkg_dir / "pyproject.toml").is_file():
        print(f"FAIL [mutmut]: missing pyproject.toml in {pkg_dir}")
        return 1

    baseline_path = _resolve_optional_path(repo_root, baseline_survivors)
    write_path = _resolve_optional_path(repo_root, write_survivors)

    ephemeral_dir: Path | None = None
    normalized_only_mutate: list[str] = []
    if only_mutate or test_paths:
        try:
            ephemeral_dir, normalized_only_mutate = stage_ephemeral_workspace(
                repo_root, pkg_dir, package_dir, only_mutate, test_paths
            )
        except ValueError as exc:
            print(f"FAIL [mutmut:{package_dir}]: {exc}")
            return 1
        work_dir = ephemeral_dir
    else:
        raw_om = load_pkg_mutmut_config(pkg_dir).get("only_mutate", [])
        if isinstance(raw_om, list):
            normalized_only_mutate = [str(p) for p in raw_om]
        work_dir = pkg_dir

    baseline_set: set[str] | None = None
    if baseline_path is not None:
        try:
            baseline_set = load_baseline_survivors(
                baseline_path,
                expected_package=package_dir,
                expected_only_mutate=normalized_only_mutate,
            )
        except ValueError as exc:
            if ephemeral_dir is not None and not keep_mutants:
                shutil.rmtree(ephemeral_dir, ignore_errors=True)
            print(f"FAIL [mutmut:{package_dir}]: {exc}")
            return 1

    if ephemeral_dir is None:
        _cleanup_mutants_dir(pkg_dir)

    venv_dir = resolve_venv_dir(repo_root)
    mutmut_bin = str(venv_dir / "bin" / "mutmut")
    run_cmd = [mutmut_bin, "run"]
    if max_children is not None:
        run_cmd.extend(["--max-children", str(max_children)])
    if targets:
        run_cmd.extend(targets)

    try:
        run_proc = run_cmd_fn(run_cmd, work_dir)
        results_proc = run_cmd_fn([mutmut_bin, "results", "--all", "true"], work_dir)
        summary = parse_mutmut_results(results_proc.stdout)
        survivors = extract_mutmut_survivors(results_proc.stdout)
        passed, reasons = evaluate_mutmut_gate(summary, min_score=min_score)

        if baseline_set is not None:
            new_survivors = sorted(set(survivors) - baseline_set)
            if new_survivors:
                passed = False
                reasons.append(
                    f"new surviving mutants > 0 ({len(new_survivors)}): {', '.join(new_survivors)}"
                )

        status = (
            "PASS"
            if (run_proc.returncode == 0 and results_proc.returncode == 0 and passed)
            else "FAIL"
        )
        print(
            f"{status} [mutmut:{package_dir}]: "
            f"killed={summary.killed} survived={summary.survived} "
            f"suspicious={summary.suspicious} timeout={summary.timeout} "
            f"no_tests={summary.no_tests} score={summary.score_percent:.1f}%"
        )
        if run_proc.returncode != 0:
            reasons.append(f"mutmut run exited {run_proc.returncode}")
        if results_proc.returncode != 0:
            reasons.append(f"mutmut results exited {results_proc.returncode}")
        for reason in reasons:
            print(f"  reason: {reason}")
        if status != "PASS":
            if run_proc.stderr.strip():
                print(run_proc.stderr.strip())
            if run_proc.stdout.strip() and summary.total == 0:
                print(run_proc.stdout.strip())
            return 1
        if write_path is not None:
            write_survivors_report(
                write_path,
                package_dir=package_dir,
                only_mutate=normalized_only_mutate,
                test_paths=list(test_paths or []),
                summary=summary,
                survivors=survivors,
            )
        return 0
    finally:
        if not keep_mutants:
            if ephemeral_dir is not None:
                shutil.rmtree(ephemeral_dir, ignore_errors=True)
            else:
                _cleanup_mutants_dir(pkg_dir)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `scripts/run_mutmut_gate.py`."""
    parser = argparse.ArgumentParser(description="Fail-closed ORCIA mutmut gate.")
    parser.add_argument(
        "--package",
        required=True,
        help="Package directory relative to repo root (e.g., apps/api, packages/orcia-core).",
    )
    parser.add_argument(
        "--only-mutate",
        action="append",
        default=None,
        help="Optional module/glob path to mutate in an ephemeral workspace (repeatable).",
    )
    parser.add_argument(
        "--test-path",
        action="append",
        default=None,
        help="Optional repo-relative test path for ephemeral workspace selection (repeatable).",
    )
    parser.add_argument(
        "--write-survivors",
        type=Path,
        default=None,
        help="Write survivor report JSON to this path when the gate passes.",
    )
    parser.add_argument(
        "--baseline-survivors",
        type=Path,
        default=None,
        help="Baseline survivor report JSON; fail closed if any new survivor appears.",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=None,
        help="Optional minimum mutation score percentage (e.g., 75).",
    )
    parser.add_argument(
        "--max-children",
        type=int,
        default=None,
        help="Optional --max-children forwarded to `mutmut run`.",
    )
    parser.add_argument(
        "--keep-mutants",
        action="store_true",
        help="Do not delete `<package>/mutants` or ephemeral workspace after the run.",
    )
    parser.add_argument(
        "targets",
        nargs="*",
        help="Optional mutant selectors passed to `mutmut run`.",
    )
    args = parser.parse_args(argv)
    return run_mutmut_gate(
        resolve_repo_root(),
        package_dir=args.package,
        targets=list(args.targets),
        only_mutate=list(args.only_mutate) if args.only_mutate else None,
        test_paths=list(args.test_path) if args.test_path else None,
        write_survivors=args.write_survivors,
        baseline_survivors=args.baseline_survivors,
        max_children=args.max_children,
        min_score=args.min_score,
        keep_mutants=bool(args.keep_mutants),
    )
