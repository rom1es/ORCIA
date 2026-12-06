"""Fail-closed `mutmut` mutation testing runner and gate for ORCIA monorepo packages."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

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


def parse_mutmut_results(stdout: str) -> MutmutSummary:
    """Parse `mutmut results --all true` output into a `MutmutSummary`.

    Unknown statuses are folded into `suspicious` so parsing fails closed.
    """
    counts: dict[str, int] = dict.fromkeys(_STATUS_TO_FIELD.values(), 0)
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line or ":" not in line:
            continue
        _name, status = line.rsplit(":", 1)
        normalized = status.strip().lower()
        field_name = _STATUS_TO_FIELD.get(normalized, "suspicious")
        counts[field_name] += 1
    return MutmutSummary(**counts)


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


def run_mutmut_gate(
    repo_root: Path,
    *,
    package_dir: str,
    targets: list[str] | None = None,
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

    venv_dir = resolve_venv_dir(repo_root)
    mutmut_bin = str(venv_dir / "bin" / "mutmut")
    run_cmd = [mutmut_bin, "run"]
    if max_children is not None:
        run_cmd.extend(["--max-children", str(max_children)])
    if targets:
        run_cmd.extend(targets)

    _cleanup_mutants_dir(pkg_dir)
    try:
        run_proc = run_cmd_fn(run_cmd, pkg_dir)
        results_proc = run_cmd_fn([mutmut_bin, "results", "--all", "true"], pkg_dir)
        summary = parse_mutmut_results(results_proc.stdout)
        passed, reasons = evaluate_mutmut_gate(summary, min_score=min_score)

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
        return 0
    finally:
        if not keep_mutants:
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
        help="Do not delete `<package>/mutants` after the run.",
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
        max_children=args.max_children,
        min_score=args.min_score,
        keep_mutants=bool(args.keep_mutants),
    )
