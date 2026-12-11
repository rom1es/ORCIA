"""Fail-closed `mutmut` mutation testing runner and gate for ORCIA monorepo packages."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from scripts.agent_check_lib._mutmut_ephemeral import (
    MutmutValidationError,
    build_survivor_triage_report,
    format_triage_lines,
    prepare_gate_workspace,
    write_survivors_report,
    write_triage_report,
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
        decisive = self.killed + self.survived + self.suspicious + self.timeout + self.no_tests
        other = self.skipped + self.not_checked + self.caught_by_type_check + self.segfault
        return decisive + other + self.interrupted

    @property
    def score_percent(self) -> float:
        """Mutation kill percentage over `killed + survived` (`0.0` if none)."""
        if self.evaluated == 0:
            return 0.0
        return (100.0 * self.killed) / self.evaluated


@dataclass(frozen=True, slots=True)
class MutmutRunResult:
    """Structured outcome from a single `mutmut` gate execution."""

    package_dir: str
    only_mutate: list[str]
    test_paths: list[str]
    baseline_path: str | None
    summary: MutmutSummary
    survivors: list[str]
    new_survivors: list[str]
    passed: bool
    exit_code: int
    reasons: list[str]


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


def _fail_gate(
    package_dir: str,
    only_mutate: list[str],
    test_paths: list[str],
    baseline_label: str | None,
    message: str,
    *,
    exit_code: int,
    prefix_pkg: bool = True,
) -> MutmutRunResult:
    tag = f"mutmut:{package_dir}" if prefix_pkg else "mutmut"
    print(f"FAIL [{tag}]: {message}")
    return MutmutRunResult(
        package_dir=package_dir,
        only_mutate=only_mutate,
        test_paths=test_paths,
        baseline_path=baseline_label,
        summary=MutmutSummary(),
        survivors=[],
        new_survivors=[],
        passed=False,
        exit_code=exit_code,
        reasons=[message],
    )


def execute_mutmut_gate(
    repo_root: Path,
    *,
    package_dir: str,
    targets: list[str] | None = None,
    only_mutate: list[str] | None = None,
    test_paths: list[str] | None = None,
    write_survivors: Path | None = None,
    baseline_survivors: Path | None = None,
    triage_report: Path | None = None,
    max_children: int | None = None,
    min_score: float | None = None,
    keep_mutants: bool = False,
    run_cmd_fn: Callable[[list[str], Path], subprocess.CompletedProcess[str]] | None = None,
) -> MutmutRunResult:
    """Execute `mutmut run` + `mutmut results --all true` and return structured result."""
    runner = run_cmd_fn or _default_run_cmd
    baseline_label = str(baseline_survivors) if baseline_survivors is not None else None
    raw_om_list, raw_tp_list = list(only_mutate or []), list(test_paths or [])
    if not package_dir.strip():
        msg = "package_dir must be non-empty"
        return _fail_gate(package_dir, raw_om_list, raw_tp_list, baseline_label, msg, exit_code=2)

    pkg_dir = (repo_root / package_dir).resolve()
    if not (pkg_dir / "pyproject.toml").is_file():
        return _fail_gate(
            package_dir,
            raw_om_list,
            raw_tp_list,
            baseline_label,
            f"missing pyproject.toml in {pkg_dir}",
            exit_code=1,
            prefix_pkg=False,
        )

    try:
        work_dir, ephemeral_dir, normalized_only_mutate, baseline_set = prepare_gate_workspace(
            repo_root,
            pkg_dir,
            package_dir,
            only_mutate,
            test_paths,
            _resolve_optional_path(repo_root, baseline_survivors),
            keep_mutants,
        )
    except MutmutValidationError as exc:
        return _fail_gate(
            package_dir, raw_om_list, raw_tp_list, baseline_label, str(exc), exit_code=2
        )

    if ephemeral_dir is None:
        _cleanup_mutants_dir(pkg_dir)

    mutmut_bin = str(resolve_venv_dir(repo_root) / "bin" / "mutmut")
    run_cmd = [mutmut_bin, "run"]
    if max_children is not None:
        run_cmd.extend(["--max-children", str(max_children)])
    if targets:
        run_cmd.extend(targets)

    write_path = _resolve_optional_path(repo_root, write_survivors)
    triage_path = _resolve_optional_path(repo_root, triage_report)
    try:
        run_proc = runner(run_cmd, work_dir)
        results_proc = runner([mutmut_bin, "results", "--all", "true"], work_dir)
        summary = parse_mutmut_results(results_proc.stdout)
        survivors = extract_mutmut_survivors(results_proc.stdout)
        passed, reasons = evaluate_mutmut_gate(summary, min_score=min_score)

        new_survivors: list[str] = []
        if baseline_set is not None:
            new_survivors = sorted(set(survivors) - baseline_set)
            if new_survivors:
                passed = False
                reasons.append(
                    f"new surviving mutants > 0 ({len(new_survivors)}): {', '.join(new_survivors)}"
                )

        ok = run_proc.returncode == 0 and results_proc.returncode == 0 and passed
        print(
            f"{'PASS' if ok else 'FAIL'} [mutmut:{package_dir}]: "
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
        if not ok:
            if run_proc.stderr.strip():
                print(run_proc.stderr.strip())
            if run_proc.stdout.strip() and summary.total == 0:
                print(run_proc.stdout.strip())
        elif write_path is not None:
            write_survivors_report(
                write_path,
                package_dir=package_dir,
                only_mutate=normalized_only_mutate,
                test_paths=raw_tp_list,
                summary=summary,
                survivors=survivors,
            )
        if triage_path is not None or survivors:
            triage_payload = build_survivor_triage_report(
                package_dir=package_dir,
                only_mutate=normalized_only_mutate,
                test_paths=raw_tp_list,
                summary=summary,
                survivors=survivors,
                new_survivors=new_survivors,
                passed=ok,
            )
            if triage_path is not None:
                write_triage_report(triage_path, triage_payload)
            for line in format_triage_lines(triage_payload):
                print(line)
        return MutmutRunResult(
            package_dir=package_dir,
            only_mutate=normalized_only_mutate,
            test_paths=raw_tp_list,
            baseline_path=baseline_label,
            summary=summary,
            survivors=survivors,
            new_survivors=new_survivors,
            passed=ok,
            exit_code=0 if ok else 1,
            reasons=[] if ok else reasons,
        )
    finally:
        if not keep_mutants:
            if ephemeral_dir is not None:
                shutil.rmtree(ephemeral_dir, ignore_errors=True)
            else:
                _cleanup_mutants_dir(pkg_dir)


def run_mutmut_gate(
    repo_root: Path,
    *,
    package_dir: str,
    targets: list[str] | None = None,
    only_mutate: list[str] | None = None,
    test_paths: list[str] | None = None,
    write_survivors: Path | None = None,
    baseline_survivors: Path | None = None,
    triage_report: Path | None = None,
    max_children: int | None = None,
    min_score: float | None = None,
    keep_mutants: bool = False,
    run_cmd_fn: Callable[[list[str], Path], subprocess.CompletedProcess[str]] | None = None,
) -> int:
    """Execute `mutmut run` + `mutmut results --all true` and enforce fail-closed checks."""
    return execute_mutmut_gate(
        repo_root,
        package_dir=package_dir,
        targets=targets,
        only_mutate=only_mutate,
        test_paths=test_paths,
        write_survivors=write_survivors,
        baseline_survivors=baseline_survivors,
        triage_report=triage_report,
        max_children=max_children,
        min_score=min_score,
        keep_mutants=keep_mutants,
        run_cmd_fn=run_cmd_fn,
    ).exit_code


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `scripts/run_mutmut_gate.py`."""
    parser = argparse.ArgumentParser(description="Fail-closed ORCIA mutmut gate.")
    target_group = parser.add_mutually_exclusive_group(required=True)
    target_group.add_argument("--package", default=None, help="Package directory relative to repo.")
    target_group.add_argument("--batch", type=Path, default=None, help="Batch manifest JSON path.")
    parser.add_argument("--story-id", default=None, help="Story id for batch output.")
    parser.add_argument("--results-out", type=Path, default=None, help="Batch results JSON.")
    parser.add_argument("--only-mutate", action="append", default=None, help="Module to mutate.")
    parser.add_argument("--test-path", action="append", default=None, help="Test path.")
    parser.add_argument("--write-survivors", type=Path, default=None, help="Survivor report JSON.")
    parser.add_argument("--baseline-survivors", type=Path, default=None, help="Baseline JSON.")
    parser.add_argument("--triage-report", type=Path, default=None, help="Tier-1 triage JSON.")
    parser.add_argument(
        "--min-score", type=float, default=None, help="Minimum mutation score (%%)."
    )
    parser.add_argument("--max-children", type=int, default=None, help="Max mutmut child procs.")
    parser.add_argument("--keep-mutants", action="store_true", help="Keep mutants/ephemeral dirs.")
    parser.add_argument("targets", nargs="*", help="Optional mutant selectors for mutmut run.")
    args = parser.parse_args(argv)
    repo_root = resolve_repo_root()
    if args.batch is not None:
        from scripts.agent_check_lib import mutmut_batch

        return mutmut_batch.run_mutmut_batch(
            repo_root,
            batch_path=args.batch,
            story_id=args.story_id,
            results_out=args.results_out,
            keep_mutants=bool(args.keep_mutants),
            default_min_score=args.min_score,
            default_max_children=args.max_children,
        )
    return run_mutmut_gate(
        repo_root,
        package_dir=str(args.package),
        targets=list(args.targets),
        only_mutate=list(args.only_mutate) if args.only_mutate is not None else None,
        test_paths=list(args.test_path) if args.test_path is not None else None,
        write_survivors=args.write_survivors,
        baseline_survivors=args.baseline_survivors,
        triage_report=args.triage_report,
        max_children=args.max_children,
        min_score=args.min_score,
        keep_mutants=bool(args.keep_mutants),
    )
