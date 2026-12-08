"""Sequential batch runner and consolidated reporting for ORCIA `mutmut` gate."""

from __future__ import annotations

import json
import math
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from scripts.agent_check_lib._mutmut_ephemeral import (
    MutmutValidationError,
    load_baseline_survivors,
    normalize_only_mutate,
)
from scripts.agent_check_lib.mutmut_gate import MutmutRunResult, execute_mutmut_gate


@dataclass(frozen=True, slots=True)
class BatchTarget:
    """Validated target entry inside a `--batch` manifest."""

    package: str
    only_mutate: list[str]
    test_selection: list[str]
    baseline_path: str | None = None
    min_score: float | None = None
    max_children: int | None = None


@dataclass(frozen=True, slots=True)
class BatchManifest:
    """Validated `--batch` manifest payload."""

    story_id: str
    targets: list[BatchTarget]


def _req_str(raw: object, label: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise MutmutValidationError(f"{label} must be a non-empty string")
    return raw.strip()


def _req_list(raw: object, label: str) -> list[str]:
    if not isinstance(raw, list) or not raw:
        raise MutmutValidationError(f"{label} must be a non-empty list of strings")
    return [_req_str(entry, f"{label}[]") for entry in raw]


def _opt_num(raw: object, label: str, *, as_int: bool) -> float | int | None:
    if raw is None:
        return None
    if isinstance(raw, bool) or not isinstance(raw, int if as_int else (int, float)):
        raise MutmutValidationError(f"{label} must be {'an int' if as_int else 'a number'} or null")
    val = float(raw)
    if not math.isfinite(val) or (val < 1 if as_int else not (0.0 <= val <= 100.0)):
        raise MutmutValidationError(f"{label} out of valid range")
    return int(raw) if as_int else val


def _parse_target(repo_root: Path, entry: object, idx: int) -> BatchTarget:
    if not isinstance(entry, dict):
        raise MutmutValidationError(f"target[{idx}] must be a JSON object")
    pkg = _req_str(entry.get("package"), f"target[{idx}].package")
    om = normalize_only_mutate(
        _req_list(entry.get("only_mutate"), f"target[{idx}].only_mutate"), pkg
    )
    ts = _req_list(entry.get("test_selection"), f"target[{idx}].test_selection")
    if bad := next((tp for tp in ts if not (repo_root / tp).exists()), None):
        raise MutmutValidationError(f"target[{idx}] invalid test_path: {bad!r}")
    raw_bp = entry.get("baseline_path")
    bp_str = _req_str(raw_bp, f"target[{idx}].baseline_path") if raw_bp is not None else None
    if bp_str is not None:
        bp = Path(bp_str)
        load_baseline_survivors(
            bp if bp.is_absolute() else (repo_root / bp),
            expected_package=pkg,
            expected_only_mutate=om,
        )
    score = _opt_num(entry.get("min_score"), f"target[{idx}].min_score", as_int=False)
    children = _opt_num(entry.get("max_children"), f"target[{idx}].max_children", as_int=True)
    return BatchTarget(
        package=pkg,
        only_mutate=om,
        test_selection=ts,
        baseline_path=bp_str,
        min_score=float(score) if score is not None else None,
        max_children=int(children) if children is not None else None,
    )


def load_batch_manifest(
    repo_root: Path, batch_path: Path, *, story_id: str | None = None
) -> BatchManifest:
    """Load and strictly validate `--batch <manifest.json>` before running `mutmut`."""
    manifest_file = batch_path if batch_path.is_absolute() else (repo_root / batch_path)
    if not manifest_file.is_file():
        raise MutmutValidationError(f"batch manifest not found: {manifest_file}")
    try:
        raw_data = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MutmutValidationError(
            f"invalid batch manifest JSON in {manifest_file}: {exc}"
        ) from exc
    if not isinstance(raw_data, dict):
        raise MutmutValidationError(f"batch manifest {manifest_file} must be a JSON object")

    raw_story = raw_data.get("story_id")
    if story_id is not None:
        resolved_story = _req_str(story_id, "--story-id")
    elif raw_story is not None:
        resolved_story = _req_str(raw_story, "manifest 'story_id'")
    else:
        resolved_story = "batch"
    if "/" in resolved_story or "\\" in resolved_story or ".." in resolved_story:
        raise MutmutValidationError(f"invalid story_id {resolved_story!r}")

    raw_targets = raw_data.get("targets")
    if not isinstance(raw_targets, list) or not raw_targets:
        raise MutmutValidationError("batch manifest 'targets' must be a non-empty list")
    return BatchManifest(
        story_id=resolved_story,
        targets=[_parse_target(repo_root, entry, idx) for idx, entry in enumerate(raw_targets)],
    )


def build_batch_payload(
    manifest: BatchManifest, results: list[tuple[BatchTarget, MutmutRunResult]]
) -> dict[str, object]:
    """Build consolidated `mutmut-results-<story_id>.json` payload."""
    passed_count = sum(1 for _t, r in results if r.passed)
    killed = sum(r.summary.killed for _t, r in results)
    survived = sum(r.summary.survived for _t, r in results)
    evaluated = killed + survived
    rows = [
        {
            "package": r.package_dir,
            "only_mutate": r.only_mutate,
            "test_selection": t.test_selection,
            "baseline_path": t.baseline_path,
            "killed": r.summary.killed,
            "survived": r.summary.survived,
            "suspicious": r.summary.suspicious,
            "timeout": r.summary.timeout,
            "no_tests": r.summary.no_tests,
            "score_percent": round(r.summary.score_percent, 2),
            "new_survivors": r.new_survivors,
            "passed": r.passed,
            "exit_code": r.exit_code,
            "reasons": r.reasons,
        }
        for t, r in results
    ]
    return {
        "schema_version": 1,
        "story_id": manifest.story_id,
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "passed": passed_count == len(results) and bool(results),
        "totals": {
            "targets": len(results),
            "passed": passed_count,
            "failed": len(results) - passed_count,
            "killed": killed,
            "survived": survived,
            "suspicious": sum(r.summary.suspicious for _t, r in results),
            "score_percent": round((100.0 * killed) / evaluated, 2) if evaluated > 0 else 0.0,
        },
        "results": rows,
    }


def format_batch_markdown(payload: dict[str, object], out_path: Path) -> str:
    """Format consolidated Markdown summary table for `stdout`."""
    hdr = (
        "| Package | Only Mutate | Killed | Survived | Suspicious "
        "| Timeout | No Tests | Score | Status |"
    )
    lines = [
        f"## Mutmut Batch Summary (`{payload['story_id']}`)",
        "",
        hdr,
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    rows = payload["results"]
    assert isinstance(rows, list)
    for r in rows:
        lines.append(
            f"| {r['package']} | {', '.join(r['only_mutate'])} | {r['killed']} | {r['survived']} "
            f"| {r['suspicious']} | {r['timeout']} | {r['no_tests']} "
            f"| {r['score_percent']:.2f}% | {'PASS' if r['passed'] else 'FAIL'} |"
        )
    t = payload["totals"]
    assert isinstance(t, dict)
    overall = "PASS" if payload["passed"] else "FAIL"
    lines.append(
        f"\nTotals: targets={t['targets']} passed={t['passed']} failed={t['failed']} "
        f"killed={t['killed']} survived={t['survived']} suspicious={t['suspicious']} "
        f"score={t['score_percent']:.2f}% status={overall}\nResults JSON: {out_path}"
    )
    return "\n".join(lines)


def run_mutmut_batch(
    repo_root: Path,
    *,
    batch_path: Path,
    story_id: str | None = None,
    results_out: Path | None = None,
    keep_mutants: bool = False,
    default_min_score: float | None = None,
    default_max_children: int | None = None,
    run_cmd_fn: Callable[[list[str], Path], subprocess.CompletedProcess[str]] | None = None,
) -> int:
    """Validate batch manifest, run all targets sequentially, and write consolidated results."""
    try:
        manifest = load_batch_manifest(repo_root, batch_path, story_id=story_id)
    except MutmutValidationError as exc:
        print(f"FAIL [mutmut:batch]: {exc}")
        return 2

    results: list[tuple[BatchTarget, MutmutRunResult]] = []
    for t in manifest.targets:
        res = execute_mutmut_gate(
            repo_root,
            package_dir=t.package,
            only_mutate=t.only_mutate,
            test_paths=t.test_selection,
            baseline_survivors=Path(t.baseline_path) if t.baseline_path else None,
            max_children=t.max_children or default_max_children,
            min_score=t.min_score if t.min_score is not None else default_min_score,
            keep_mutants=keep_mutants,
            run_cmd_fn=run_cmd_fn,
        )
        results.append((t, res))
    payload = build_batch_payload(manifest, results)
    out_path = repo_root / ".agent_check" / "tmp" / f"mutmut-results-{manifest.story_id}.json"
    if results_out is not None:
        out_path = results_out if results_out.is_absolute() else (repo_root / results_out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(format_batch_markdown(payload, out_path))
    return 2 if any(r.exit_code == 2 for _t, r in results) else (0 if payload["passed"] else 1)
