#!/usr/bin/env python3
"""Stdlib-only CI reliability telemetry aggregator for Playwright E2E and Nightly quality runs."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_STATUS_KEY = {"expected": "passed", "unexpected": "failed", "flaky": "flaky", "skipped": "skipped"}


def _compute_rates(passed: int, failed: int, flaky: int) -> tuple[float, float]:
    executed = passed + failed + flaky
    if executed == 0:
        return 0.0, 0.0
    return round((100.0 * passed) / executed, 2), round((100.0 * flaky) / executed, 2)


def _walk_playwright_suite(
    suite: dict[str, Any],
    top_title: str,
    suite_stats: dict[str, dict[str, int]],
    flaky_tests: list[dict[str, str]],
) -> None:
    bucket = suite_stats.setdefault(
        top_title, {"total": 0, "passed": 0, "failed": 0, "flaky": 0, "skipped": 0}
    )
    specs = suite.get("specs")
    if isinstance(specs, list):
        for spec in specs:
            if not isinstance(spec, dict):
                continue
            spec_title = str(spec.get("title") or "<unnamed>")
            tests = spec.get("tests")
            if isinstance(tests, list):
                for test in tests:
                    if not isinstance(test, dict):
                        continue
                    status = str(test.get("status") or "")
                    bucket["total"] += 1
                    if key := _STATUS_KEY.get(status):
                        bucket[key] += 1
                    if status == "flaky":
                        flaky_tests.append({"suite": top_title, "title": spec_title})
    children = suite.get("suites")
    if isinstance(children, list):
        for child in children:
            if isinstance(child, dict):
                _walk_playwright_suite(child, top_title, suite_stats, flaky_tests)


def summarize_e2e_directory(
    input_dir: Path, *, merged_output: Path | None = None
) -> dict[str, Any]:
    """Aggregate sharded Playwright JSON reports into pass/flake telemetry."""
    shards = sorted(input_dir.rglob("playwright-results-shard-*.json"))
    shards_parsed = 0
    merged_suites: list[Any] = []
    suite_stats: dict[str, dict[str, int]] = {}
    flaky_tests: list[dict[str, str]] = []
    parse_errors: list[str] = []

    for shard_path in shards:
        try:
            data = json.loads(shard_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            parse_errors.append(f"{shard_path}: {exc}")
            continue
        if not isinstance(data, dict):
            parse_errors.append(f"{shard_path}: root must be a JSON object")
            continue
        shards_parsed += 1
        suites_raw = data.get("suites")
        if isinstance(suites_raw, list):
            merged_suites.extend(suites_raw)
            for top in suites_raw:
                if isinstance(top, dict):
                    top_title = str(top.get("title") or top.get("file") or "<root>")
                    _walk_playwright_suite(top, top_title, suite_stats, flaky_tests)

    totals = {
        k: sum(st[k] for st in suite_stats.values())
        for k in ("total", "passed", "failed", "flaky", "skipped")
    }
    pass_rate, flake_rate = _compute_rates(totals["passed"], totals["failed"], totals["flaky"])
    suites_out = {
        name: {
            **suite_stats[name],
            "pass_rate_percent": (
                r := _compute_rates(
                    suite_stats[name]["passed"],
                    suite_stats[name]["failed"],
                    suite_stats[name]["flaky"],
                )
            )[0],
            "flake_rate_percent": r[1],
        }
        for name in sorted(suite_stats)
    }
    if merged_output is not None:
        merged_output.parent.mkdir(parents=True, exist_ok=True)
        merged_output.write_text(
            json.dumps({"shards": shards_parsed, "suites": merged_suites}, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Merged {shards_parsed} shards, PNG count={len(list(input_dir.rglob('*.png')))}")

    return {
        "schema_version": 1,
        "suite": "playwright-e2e",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "retries_policy": 0,
        "shards_found": len(shards),
        "shards_parsed": shards_parsed,
        "totals": totals,
        "pass_rate_percent": pass_rate,
        "flake_rate_percent": flake_rate,
        "suites": suites_out,
        "flaky_tests": flaky_tests,
        "parse_errors": parse_errors,
    }


def summarize_nightly_directory(input_dir: Path) -> dict[str, Any]:
    """Aggregate Nightly perf, mutmut triage, L4b live eval, and E2E summary JSON artifacts."""
    patterns = (
        ("perf_benchmarks", "*perf_benchmarks_report*.json"),
        ("mutmut_triage", "*mutmut-triage*.json"),
        ("l4b_live_eval", "*l4b_live_eval_report*.json"),
        ("e2e_reliability", "*e2e-reliability-summary*.json"),
    )
    suites: dict[str, list[dict[str, Any]]] = {name: [] for name, _ in patterns}
    parse_errors: list[str] = []
    tier1_total = 0

    for category, pattern in patterns:
        for path in sorted(input_dir.rglob(pattern)):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                parse_errors.append(f"{path}: {exc}")
                continue
            if not isinstance(data, dict):
                parse_errors.append(f"{path}: root must be a JSON object")
                continue
            suites[category].append({"file": path.relative_to(input_dir).as_posix(), **data})
            if category == "mutmut_triage":
                t1 = data.get("tier1_survived", 0)
                if isinstance(t1, int) and not isinstance(t1, bool):
                    tier1_total += t1

    return {
        "schema_version": 1,
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "suites": suites,
        "mutmut_tier1_survivors_total": tier1_total,
        "parse_errors": parse_errors,
    }


def _append_step_summary(summary_path: str | None, lines: list[str]) -> None:
    if not summary_path or not summary_path.strip():
        return
    target = Path(summary_path.strip())
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `scripts/ci_reliability_summary.py`."""
    parser = argparse.ArgumentParser(description="ORCIA CI reliability telemetry summary.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("e2e", "nightly"):
        sp = sub.add_parser(name)
        sp.add_argument("--input-dir", type=Path, required=True)
        sp.add_argument("--output", type=Path, required=True)
        if name == "e2e":
            sp.add_argument("--merged-output", type=Path, default=None)
        sp.add_argument("--github-step-summary", default=None)

    args = parser.parse_args(argv)
    if args.command == "e2e":
        payload = summarize_e2e_directory(args.input_dir, merged_output=args.merged_output)
        t = payload["totals"]
        md = [
            "### E2E Reliability Summary (`--retries=0`)",
            "| Shards | Total | Passed | Failed | Flaky | Skipped | Pass Rate | Flake Rate |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|",
            f"| {payload['shards_parsed']}/{payload['shards_found']} | {t['total']} | "
            f"{t['passed']} | {t['failed']} | {t['flaky']} | {t['skipped']} | "
            f"{payload['pass_rate_percent']}% | {payload['flake_rate_percent']}% |",
        ]
    else:
        payload = summarize_nightly_directory(args.input_dir)
        s = payload["suites"]
        n_perf, n_mt = len(s["perf_benchmarks"]), len(s["mutmut_triage"])
        n_l4b, n_e2e = len(s["l4b_live_eval"]), len(s["e2e_reliability"])
        tier1_surv = payload["mutmut_tier1_survivors_total"]
        md = [
            "### Nightly Reliability & Triage Summary",
            "| Suite | Artifacts | Key Metric |",
            "|---|---:|---|",
            f"| Perf Benchmarks | {n_perf} | reports={n_perf} |",
            f"| Mutmut Triage | {n_mt} | tier1_survivors={tier1_surv} |",
            f"| L4b Live Evals | {n_l4b} | reports={n_l4b} |",
            f"| E2E Reliability | {n_e2e} | reports={n_e2e} |",
        ]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _append_step_summary(args.github_step_summary, md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
