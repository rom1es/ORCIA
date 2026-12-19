#!/usr/bin/env python3
"""Token-first staged check runner for ORCIA (`T-D4`, `T-D5`, `T-D6`)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.agent_check_lib.bounded_exec import (  # noqa: E402
    DEFAULT_KILL_GRACE_S,
    run_bounded_command,
)
from scripts.agent_check_lib.budgets import run_stage_budget  # noqa: E402
from scripts.agent_check_lib.changes import normalize_file_args  # noqa: E402
from scripts.agent_check_lib.close_story import main as close_story_main  # noqa: E402
from scripts.agent_check_lib.env import resolve_toolchain_env  # noqa: E402
from scripts.agent_check_lib.finops_helpers import (  # noqa: E402
    fmt_check_main,
    fmt_fix_main,
    phase0_main,
)
from scripts.agent_check_lib.fixer_guard import main as fixer_guard_main  # noqa: E402
from scripts.agent_check_lib.gate_runner import run_deterministic_gates  # noqa: E402
from scripts.agent_check_lib.playwright_shards import run_playwright_shards  # noqa: E402
from scripts.agent_check_lib.stage_diff import main as stage_diff_main  # noqa: E402
from scripts.agent_check_lib.stages import run_with_bounce  # noqa: E402
from scripts.agent_check_lib.token_discovery import default_transcripts_dir  # noqa: E402
from scripts.agent_search import main as agent_search_main  # noqa: E402
from scripts.preflight_story_scope import main as preflight_main  # noqa: E402


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent_check.py",
        description=(
            "ORCIA token-first staged check runner "
            "(static|impact|full|all|fuzz|budget|gate|e2e-shards|preflight|phase0|fmt-check|fmt-fix|run|search|stage-diff|fixer-guard|close-story)."
        ),
    )
    parser.add_argument(
        "stage",
        choices=(
            "static",
            "impact",
            "full",
            "all",
            "fuzz",
            "budget",
            "gate",
            "e2e-shards",
            "preflight",
        ),
        help="Execution stage to run.",
    )
    parser.add_argument("--files", nargs="+", default=None, help="Explicit touched file paths.")
    parser.add_argument("--no-skip", action="store_true", help="Ignore receipts; force execution.")
    parser.add_argument("--maxfail", type=int, default=None, help="Abort impact after N fails.")
    parser.add_argument("--explain", action="store_true", help="Explain impact test selection.")
    parser.add_argument("--budget", action="store_true", help="Also verify runtime budgets.")
    parser.add_argument(
        "--max-unit-test-s",
        type=float,
        default=None,
        help="Override per-unit-test duration cap (s) for `budget` (CLI > env > config).",
    )
    parser.add_argument(
        "--profile",
        choices=("post-worker", "post-fixer", "pre-merge"),
        default="post-worker",
        help="Deterministic gate profile when `stage == gate`.",
    )
    parser.add_argument(
        "--worker-finish",
        type=Path,
        default=None,
        help="Optional worker finish JSON path for contradiction telemetry.",
    )
    parser.add_argument(
        "--verdict-out",
        type=Path,
        default=None,
        help="Output path for deterministic gate verdict JSON.",
    )
    parser.add_argument(
        "--coverage-xml",
        type=Path,
        default=None,
        help="Cobertura coverage XML path for `pre-merge` gate enforcement.",
    )
    parser.add_argument(
        "--base-rev",
        default=None,
        help="Explicit base Git revision for diff-cover and Tier-1 coverage.",
    )
    parser.add_argument(
        "--skip-docs-site",
        action="store_true",
        help="Skip `check_implementation_docs.py` and `site:check` in `full` and `gate`.",
    )
    parser.add_argument(
        "--skip-coverage",
        action="store_true",
        help="Skip `coverage-gate` and `diff-cover` in `gate --profile pre-merge`.",
    )
    parser.add_argument(
        "--reuse-fast-verdict",
        action="store_true",
        help="Reuse digest-verified `pre-merge-fast` check results in `gate --profile pre-merge`.",
    )
    parser.add_argument(
        "--auto-format",
        action="store_true",
        help="Run `ruff check --fix` and `ruff format` before `gate` checks.",
    )
    parser.add_argument(
        "--timeout-s",
        type=int,
        default=120,
        help="Per-check timeout in seconds for `gate` execution.",
    )
    parser.add_argument(
        "--spec-scope",
        nargs="+",
        default=None,
        help="Optional Playwright spec files, directories, or globs for `e2e-shards`.",
    )
    parser.add_argument("--shards", type=int, default=4, help="Playwright shards for `e2e-shards`.")
    parser.add_argument("--concurrency", type=int, default=1, help="Max concurrent shards.")
    parser.add_argument("--shard-timeout-s", type=int, default=600, help="Per-shard timeout (s).")
    parser.add_argument("--story", type=Path, default=None, help="Story Markdown for `preflight`.")
    parser.add_argument("--impact-json", type=Path, default=None, help="Impact JSON path.")
    parser.add_argument("--impact-files", nargs="+", default=None, help="Extra impacted paths.")
    parser.add_argument(
        "--max-files",
        type=int,
        default=None,
        help="Scope ceiling override for `preflight` (defaults to guardrails config).",
    )
    parser.add_argument("--allow-oversize", action="store_true", help="Allow > max-files.")
    parser.add_argument("--reason", default="", help="Override rationale for --allow-oversize.")
    parser.add_argument("--root", type=Path, default=None, help="Repo root for `preflight`.")
    parser.add_argument(
        "--story-id",
        default=None,
        help="Optional story ID for `gate` fixer-guard enforcement.",
    )
    return parser


def _load_worker_finish(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.is_file():
        return None
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _dispatch_subcommand(argv: list[str]) -> int | None:
    if not argv:
        return None
    if argv[0] == "run":
        run_parser = argparse.ArgumentParser(prog="agent_check.py run")
        run_parser.add_argument("--timeout-s", type=float, default=300.0)
        run_parser.add_argument("--kill-grace-s", type=float, default=float(DEFAULT_KILL_GRACE_S))
        run_parser.add_argument("--label", default="run")
        run_parser.add_argument("cmd", nargs=argparse.REMAINDER)
        run_args = run_parser.parse_args(argv[1:])
        target_cmd = list(run_args.cmd)
        if target_cmd and target_cmd[0] == "--":
            target_cmd = target_cmd[1:]
        if not target_cmd:
            run_parser.error("Expected a command after `run`.")
        env_info = resolve_toolchain_env(_REPO_ROOT)
        try:
            res = run_bounded_command(
                target_cmd,
                _REPO_ROOT,
                env_info.subprocess_env(),
                label=run_args.label,
                timeout_s=run_args.timeout_s,
                kill_grace_s=run_args.kill_grace_s,
                repo_root=_REPO_ROOT,
            )
        except FileNotFoundError as exc:
            print(f"FAIL [run]: {exc}")
            return 127
        if res.excerpt:
            print(res.excerpt)
        return res.returncode
    if argv[0] == "search":
        rest = argv[1:]
        search_argv = rest if "--root" in rest else ["--root", str(_REPO_ROOT), *rest]
        return agent_search_main(search_argv)
    if argv[0] == "stage-diff":
        rest = argv[1:]
        sd_argv = rest if "--root" in rest else ["--root", str(_REPO_ROOT), *rest]
        return stage_diff_main(sd_argv)
    if argv[0] == "fixer-guard":
        rest = argv[1:]
        has_root = any(arg == "--root" or arg.startswith("--root=") for arg in rest)
        has_help = any(arg in {"-h", "--help"} for arg in rest)
        fg_argv = rest if (has_root or has_help) else ["--root", str(_REPO_ROOT), *rest]
        return fixer_guard_main(fg_argv)
    if argv[0] == "close-story":
        rest = argv[1:]
        has_root = any(arg == "--root" or arg.startswith("--root=") for arg in rest)
        has_help = any(arg in {"-h", "--help"} for arg in rest)
        has_tdir = any(
            arg == "--transcripts-dir" or arg.startswith("--transcripts-dir=") for arg in rest
        )
        cs_argv = rest if (has_root or has_help) else ["--root", str(_REPO_ROOT), *rest]
        if (
            not has_help
            and not has_tdir
            and not os.environ.get("ORCIA_TRANSCRIPTS_DIR", "").strip()
        ):
            default_tdir = default_transcripts_dir()
            if default_tdir is not None:
                cs_argv = ["--transcripts-dir", str(default_tdir), *cs_argv]
        return close_story_main(cs_argv)
    if argv[0] == "phase0":
        rest = argv[1:]
        has_root = any(arg == "--root" or arg.startswith("--root=") for arg in rest)
        has_help = any(arg in {"-h", "--help"} for arg in rest)
        p0_argv = rest if (has_root or has_help) else ["--root", str(_REPO_ROOT), *rest]
        return phase0_main(p0_argv)
    if argv[0] == "fmt-check":
        rest = argv[1:]
        has_root = any(arg == "--root" or arg.startswith("--root=") for arg in rest)
        has_help = any(arg in {"-h", "--help"} for arg in rest)
        fc_argv = rest if (has_root or has_help) else ["--root", str(_REPO_ROOT), *rest]
        return fmt_check_main(fc_argv)
    if argv[0] == "fmt-fix":
        rest = argv[1:]
        has_root = any(arg == "--root" or arg.startswith("--root=") for arg in rest)
        has_help = any(arg in {"-h", "--help"} for arg in rest)
        ff_argv = rest if (has_root or has_help) else ["--root", str(_REPO_ROOT), *rest]
        return fmt_fix_main(ff_argv)
    return None


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if (sub_rc := _dispatch_subcommand(raw_argv)) is not None:
        return sub_rc

    parser = _build_parser()
    args = parser.parse_args(raw_argv)
    if args.maxfail is not None and args.stage == "full":
        parser.error("--maxfail is only supported on Stage 2 (`impact`), never `full`.")
    if args.stage == "preflight":
        if args.story is None:
            parser.error("--story is required when `stage == preflight`.")
        pf_argv = ["--story", str(args.story)]
        if args.max_files is not None:
            pf_argv.extend(["--max-files", str(args.max_files)])
        pf_argv.extend(["--root", str(args.root or _REPO_ROOT)])
        if args.impact_json is not None:
            pf_argv.extend(["--impact-json", str(args.impact_json)])
        if args.impact_files:
            pf_argv.extend(["--impact-files", *args.impact_files])
        if args.allow_oversize:
            pf_argv.append("--allow-oversize")
        if args.reason:
            pf_argv.extend(["--reason", args.reason])
        return preflight_main(pf_argv)

    env_info = resolve_toolchain_env(_REPO_ROOT)
    if args.stage == "budget":
        budget_kwargs: dict[str, Any] = {"max_unit_test_s": args.max_unit_test_s}
        if args.no_skip:
            budget_kwargs["no_skip"] = True
        try:
            return run_stage_budget(env_info, **budget_kwargs)
        except ValueError as exc:
            print(f"FAIL [agent_check]: {exc}", file=sys.stderr)
            return 1
    if args.stage == "e2e-shards":
        sh_verdict = run_playwright_shards(
            env_info,
            scopes=args.spec_scope,
            shard_count=args.shards,
            concurrency=args.concurrency,
            shard_timeout_s=args.shard_timeout_s,
            verdict_path=args.verdict_out,
        )
        sh_status = "PASS" if sh_verdict.passed else "FAIL"
        print(
            f"{sh_status} [e2e-shards]: "
            f"{len(sh_verdict.executed_specs)}/{len(sh_verdict.expected_specs)} specs "
            f"across {sh_verdict.shard_count} shard(s) -> {sh_verdict.verdict_path}"
        )
        return 0 if sh_verdict.passed else 1
    touched = normalize_file_args(env_info.repo_root, args.files)
    if args.stage == "gate":
        gate_kwargs: dict[str, Any] = {
            "profile": args.profile,
            "touched_files": touched,
            "worker_finish": _load_worker_finish(args.worker_finish),
            "verdict_path": args.verdict_out,
            "coverage_xml_path": args.coverage_xml,
            "timeout_s": args.timeout_s,
            "base_rev": args.base_rev,
            "story_id": args.story_id,
        }
        if args.skip_docs_site:
            gate_kwargs["skip_docs_site"] = True
        if args.skip_coverage:
            gate_kwargs["skip_coverage"] = True
        if args.auto_format:
            gate_kwargs["auto_format"] = True
        if args.reuse_fast_verdict and not args.no_skip:
            gate_kwargs["reuse_fast_verdict"] = True
        if args.no_skip:
            gate_kwargs["no_skip"] = True
        try:
            verdict = run_deterministic_gates(env_info, **gate_kwargs)
        except ValueError as exc:
            print(f"FAIL [agent_check]: {exc}", file=sys.stderr)
            return 1
        status = "PASS" if verdict.passed else "FAIL"
        reused_note = (
            " (reused fast verdict)" if getattr(verdict, "reused_fast_verdict", False) else ""
        )
        print(
            f"{status} [gate:{verdict.profile}]: "
            f"{sum(1 for c in verdict.checks if c.passed)}/{len(verdict.checks)} checks -> "
            f"{verdict.verdict_path}{reused_note}"
        )
        return 0 if verdict.passed else 1
    bounce_kwargs: dict[str, Any] = {
        "stage": args.stage,
        "touched_files": touched,
        "no_skip": bool(args.no_skip),
        "maxfail": args.maxfail,
        "explain": bool(args.explain),
        "scoped_files": bool(args.files),
        "base_rev": args.base_rev,
    }
    if args.skip_docs_site:
        bounce_kwargs["skip_docs_site"] = True
    try:
        rc = run_with_bounce(env_info, **bounce_kwargs)
    except ValueError as exc:
        print(f"FAIL [agent_check]: {exc}", file=sys.stderr)
        return 1
    if rc == 0 and args.budget:
        budget_kwargs = {"max_unit_test_s": args.max_unit_test_s}
        if args.no_skip:
            budget_kwargs["no_skip"] = True
        try:
            return run_stage_budget(env_info, **budget_kwargs)
        except ValueError as exc:
            print(f"FAIL [agent_check]: {exc}", file=sys.stderr)
            return 1
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
