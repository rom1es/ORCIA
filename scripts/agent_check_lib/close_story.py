#!/usr/bin/env python3
"""Fail-closed 11-step deterministic story closure runner (`REQ-01`, `REQ-02`, `INV-4`)."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.close_story_helpers import (
    build_close_story_parser,
    build_fast_precheck_steps,
    build_full_step_cmd,
    format_step_failure,
    has_active_bounce_state,
    has_python_diff_vs_base,
    needs_coverage_xml_recovery,
    needs_full_no_skip_for_coverage,
    resolve_close_transcripts_dir,
    resolve_exec_conv_ids,
    resolve_plan_arg,
    sync_tlr_readme_if_present,
)
from scripts.agent_check_lib.env import ToolchainEnv, resolve_toolchain_env
from scripts.agent_check_lib.output import format_skip_line
from scripts.agent_check_lib.receipts import (
    compute_code_digest,
    has_full_receipt_candidates,
    has_matching_full_receipt,
)
from scripts.agent_check_lib.runner_exec import CommandResult, run_cmd
from scripts.agent_check_lib.token_kpi import normalize_conv_ids
from scripts.tlr_generator_lib.lineage import TlrValidationError
from scripts.tlr_generator_lib.parsers import parse_plan_document, sanitize_story_slug

_REPO_ROOT = Path(__file__).resolve().parents[2]
ALLOWED_CLOSURE_STATUSES: frozenset[str] = frozenset({"built", "done"})
CLOSE_STORY_TOTAL_STEPS: int = 11
DEFAULT_STEP_TIMEOUT_S: float = 600.0
STEP_TIMEOUTS_S: dict[str, float] = {
    "full": 1800.0,
    "pre-merge": 900.0,
}

CloseRunnerFn = Callable[[list[str], Path, dict[str, str]], CommandResult]


class CloseStoryError(ValueError):
    """Raised when `close-story` preconditions fail before running closure steps."""


@dataclass(frozen=True, slots=True)
class CloseStoryResult:
    """Outcome summary returned by `run_close_story`."""

    passed: bool
    steps_executed: int
    total_steps: int
    failed_step: str | None
    returncode: int
    message: str


def _sync_tlr_readme_if_present(repo_root: Path) -> None:
    sync_tlr_readme_if_present(repo_root)


def _run_step_default(
    cmd: list[str], cwd: Path, env: dict[str, str], timeout_s: float = DEFAULT_STEP_TIMEOUT_S
) -> CommandResult:
    return run_cmd(cmd, cwd, env, timeout_s=timeout_s)


_default_runner: CloseRunnerFn = _run_step_default


def _can_skip_full_step(
    repo_root: Path,
    env_info: ToolchainEnv,
    *,
    base_rev: str,
    no_skip: bool,
) -> tuple[bool, str | None]:
    if no_skip or not has_full_receipt_candidates(repo_root):
        return False, None
    digest = compute_code_digest(repo_root, env_info)
    has_py_changes = has_python_diff_vs_base(repo_root, base_rev=base_rev)
    if has_py_changes and has_active_bounce_state(repo_root):
        return False, None
    if has_matching_full_receipt(
        repo_root,
        digest,
        base_rev=base_rev,
        skip_docs_site=True,
        require_coverage_xml=has_py_changes,
    ):
        return True, digest
    return False, None


def validate_close_story_preconditions(
    plan_path: Path,
    *,
    base_rev_override: str | None = None,
) -> tuple[str, str, dict[str, Any]]:
    """Verify plan existence, terminal status, valid `baseline_revision`, and AD-17 table."""
    if not plan_path.is_file():
        raise CloseStoryError(f"Missing plan file: {plan_path}")
    try:
        plan_doc = parse_plan_document(plan_path)
    except TlrValidationError as exc:
        raise CloseStoryError(str(exc)) from exc
    frontmatter = plan_doc.frontmatter
    status = str(frontmatter.get("status") or "").strip().lower()
    if status not in ALLOWED_CLOSURE_STATUSES:
        raise CloseStoryError(
            f"Plan status must be 'built' or 'done', got {status!r} ({plan_path})"
        )
    raw_base_rev = (
        base_rev_override
        if base_rev_override is not None
        else str(frontmatter.get("baseline_revision") or "")
    )
    effective_base_rev = raw_base_rev.strip()
    if not effective_base_rev or effective_base_rev.upper() == "NO_VCS":
        raise CloseStoryError(f"Missing, empty, or NO_VCS baseline_revision in {plan_path}")
    if plan_doc.ad17_errors:
        raise CloseStoryError(f"{'; '.join(plan_doc.ad17_errors)} ({plan_path})")
    return status, effective_base_rev, frontmatter


def _resolve_plan_arg(repo_root: Path, plan_path: Path) -> str:
    return resolve_plan_arg(repo_root, plan_path)


def _resolve_transcripts_dir(transcripts_dir: str | None) -> str | None:
    return resolve_close_transcripts_dir(transcripts_dir)


def _resolve_exec_conv_ids(conv: str | Sequence[str] | None) -> list[str]:
    return resolve_exec_conv_ids(conv)


def build_close_story_steps(
    env_info: ToolchainEnv,
    *,
    plan_path: Path,
    base_rev: str,
    story: str | None = None,
    domain: str = "General (feature)",
    conv: str | Sequence[str] | None = None,
    transcripts_dir: str | None = None,
    mutmut_results: Path | None = None,
    date: str | None = None,
    frontmatter: dict[str, Any] | None = None,
    no_skip: bool = False,
) -> list[tuple[str, list[str]]]:
    """Construct the ordered 11-step fail-fast closure sequence."""
    py = str(env_info.python_bin)
    pnpm = env_info.pnpm_bin
    root = env_info.repo_root
    fm = frontmatter or {}
    explicit_story = sanitize_story_slug(story)
    token_story = (
        explicit_story
        or sanitize_story_slug(str(fm.get("ticket") or ""))
        or plan_path.stem.removesuffix("-plan")
    )
    raw_plan_conv = fm.get("plan_conv_id")
    plan_conv_ids = normalize_conv_ids(
        [str(x) for x in raw_plan_conv]
        if isinstance(raw_plan_conv, Sequence) and not isinstance(raw_plan_conv, str)
        else (str(raw_plan_conv) if raw_plan_conv is not None else None)
    )
    exec_ids = _resolve_exec_conv_ids(conv)
    conv_ids = normalize_conv_ids([*plan_conv_ids, *exec_ids])

    token_cmd = [py, "scripts/agent_token_report.py"]
    resolved_tdir = _resolve_transcripts_dir(transcripts_dir)
    if resolved_tdir is not None:
        token_cmd.extend(["--transcripts-dir", resolved_tdir])
    for cid in conv_ids:
        token_cmd.extend(["--conv", cid])
    token_cmd.extend(["--format", "json", "--output", ".agent_check/token_report.json"])

    tlr_cmd = [py, "scripts/generate_story_tlr.py", "--repo-root", str(root)]
    if explicit_story:
        tlr_cmd.extend(["--story", explicit_story])
    tlr_cmd.extend([
        "--plan", _resolve_plan_arg(root, plan_path), "--domain", domain,
        "--gate-verdict", ".agent_check/gate_verdict.json",
        "--token-report-json", ".agent_check/token_report.json",
        "--base-rev", base_rev,
    ])  # fmt: skip
    if date and date.strip():
        tlr_cmd.extend(["--date", date.strip()])
    resolved_mutmut: Path | None = mutmut_results
    if resolved_mutmut is None and token_story:
        candidate = root / ".agent_check" / "tmp" / f"mutmut-results-{token_story}.json"
        if candidate.is_file():
            resolved_mutmut = candidate
    if resolved_mutmut is not None:
        tlr_cmd.extend(["--mutmut-results", str(resolved_mutmut)])
    tlr_cmd.append("--sync-index")

    ruff = str(env_info.ruff_bin)
    pre_merge_cmd = [
        py, "scripts/agent_check.py", "gate", "--profile", "pre-merge",
        "--base-rev", base_rev, "--skip-docs-site",
    ]  # fmt: skip
    no_skip_flag = ["--no-skip"] if no_skip else []
    full_cmd = build_full_step_cmd(env_info, base_rev=base_rev, no_skip=no_skip)
    step6_cmd = pre_merge_cmd if no_skip else [*pre_merge_cmd, "--reuse-fast-verdict"]
    fast_prechecks = build_fast_precheck_steps(env_info, base_rev=base_rev)
    return [
        ("ruff-check", [ruff, "check", "."]),
        ("ruff-format", [ruff, "format", "--check", "."]),
        *fast_prechecks,
        ("pre-merge-fast", [*pre_merge_cmd, "--skip-coverage"]),
        ("budget", [py, "scripts/agent_check.py", "budget", *no_skip_flag]),
        ("full", full_cmd),
        ("pre-merge", step6_cmd),
        ("token-report", token_cmd),
        ("generate-tlr", tlr_cmd),
        ("site:sync", [pnpm, "site:sync"]),
        ("check_docs", [py, "scripts/check_implementation_docs.py"]),
        ("site:check", [pnpm, "site:check"]),
    ]


def run_close_story(
    *,
    plan_path: Path,
    repo_root: Path,
    story: str | None = None,
    domain: str = "General (feature)",
    conv: str | Sequence[str] | None = None,
    transcripts_dir: str | None = None,
    mutmut_results: Path | None = None,
    base_rev: str | None = None,
    date: str | None = None,
    no_skip: bool = False,
    env_info: ToolchainEnv | None = None,
    runner: CloseRunnerFn | None = None,
) -> CloseStoryResult:
    """Validate closure preconditions and execute steps 1–11 sequentially (fail-fast)."""
    resolved_root = repo_root.resolve()
    resolved_plan = plan_path if plan_path.is_absolute() else (resolved_root / plan_path)
    try:
        _, effective_base_rev, fm = validate_close_story_preconditions(
            resolved_plan, base_rev_override=base_rev
        )
        resolved_tdir = _resolve_transcripts_dir(transcripts_dir)
        tdir_path = Path(resolved_tdir).expanduser() if resolved_tdir is not None else None
        if tdir_path is not None and tdir_path.is_dir() and not _resolve_exec_conv_ids(conv):
            raise CloseStoryError(
                "Missing execution conversation ID (--conv or ANTIGRAVITY_CONVERSATION_ID) "
                "while transcripts directory exists; plan_conv_id alone is insufficient."
            )
        active_env = env_info if env_info is not None else resolve_toolchain_env(resolved_root)
    except (CloseStoryError, RuntimeError) as exc:
        return CloseStoryResult(
            passed=False,
            steps_executed=0,
            total_steps=CLOSE_STORY_TOTAL_STEPS,
            failed_step="preconditions",
            returncode=1,
            message=str(exc),
        )

    steps = build_close_story_steps(
        active_env,
        plan_path=resolved_plan,
        base_rev=effective_base_rev,
        story=story,
        domain=domain,
        conv=conv,
        transcripts_dir=transcripts_dir,
        mutmut_results=mutmut_results,
        date=date,
        frontmatter=fm,
        no_skip=no_skip,
    )
    sub_env = active_env.subprocess_env()
    if resolved_tdir is not None:
        sub_env["ORCIA_TRANSCRIPTS_DIR"] = resolved_tdir
    skip_full, full_digest = _can_skip_full_step(
        resolved_root, active_env, base_rev=effective_base_rev, no_skip=no_skip
    )

    def _exec(step_cmd: list[str], step_key: str) -> CommandResult:
        if runner is not None:
            return runner(step_cmd, resolved_root, sub_env)
        if _default_runner is _run_step_default:
            timeout_s = STEP_TIMEOUTS_S.get(step_key, DEFAULT_STEP_TIMEOUT_S)
            return _run_step_default(step_cmd, resolved_root, sub_env, timeout_s=timeout_s)
        return _default_runner(step_cmd, resolved_root, sub_env)

    executed_count = 0
    full_ran_no_skip = False
    for idx, (step_name, cmd) in enumerate(steps, start=1):
        if step_name == "full" and skip_full and full_digest is not None:
            print(format_skip_line("full", full_digest))
            continue
        if (
            step_name == "full"
            and not no_skip
            and needs_full_no_skip_for_coverage(resolved_root, base_rev=effective_base_rev)
        ):
            cmd = build_full_step_cmd(active_env, base_rev=effective_base_rev, no_skip=True)
        if step_name == "pre-merge" and needs_coverage_xml_recovery(
            resolved_root, base_rev=effective_base_rev
        ):
            if not full_ran_no_skip:
                rec_cmd = build_full_step_cmd(active_env, base_rev=effective_base_rev, no_skip=True)
                rec_res = _exec(rec_cmd, "full")
                full_ran_no_skip = True
                if rec_res.returncode != 0:
                    return CloseStoryResult(
                        False,
                        executed_count,
                        len(steps),
                        "full-coverage-recovery",
                        rec_res.returncode or 1,
                        format_step_failure(rec_res, "coverage recovery"),
                    )
            if needs_coverage_xml_recovery(resolved_root, base_rev=effective_base_rev):
                return CloseStoryResult(
                    False,
                    executed_count,
                    len(steps),
                    "full-coverage-recovery",
                    1,
                    "missing or empty .agent_check/coverage.xml after full --no-skip",
                )
        if step_name == "check_docs":
            _sync_tlr_readme_if_present(resolved_root)
        executed_count += 1
        res = _exec(cmd, step_name)
        if step_name == "full" and "--no-skip" in cmd:
            full_ran_no_skip = True
        if res.returncode != 0:
            return CloseStoryResult(
                False,
                executed_count,
                len(steps),
                step_name,
                res.returncode or 1,
                format_step_failure(res, f"step {idx}/{len(steps)} ({step_name})"),
            )

    label = (
        sanitize_story_slug(story)
        or sanitize_story_slug(str(fm.get("ticket") or ""))
        or resolved_plan.stem
    )
    summary_msg = (
        f"{executed_count}/{len(steps)} steps executed (skipped full: {full_digest[:12]})"
        f" for {label}"
        if skip_full and full_digest is not None
        else f"{len(steps)}/{len(steps)} steps completed for {label}"
    )
    return CloseStoryResult(
        passed=True,
        steps_executed=executed_count,
        total_steps=len(steps),
        failed_step=None,
        returncode=0,
        message=summary_msg,
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `agent_check.py close-story`."""
    args = build_close_story_parser(_REPO_ROOT).parse_args(argv)
    result = run_close_story(
        plan_path=args.plan,
        repo_root=args.root,
        story=args.story,
        domain=args.domain,
        conv=args.conv,
        transcripts_dir=args.transcripts_dir,
        mutmut_results=args.mutmut_results,
        base_rev=args.base_rev,
        date=args.date,
        no_skip=args.no_skip,
    )
    if not result.passed:
        print(f"FAIL [close-story]: {result.message}", file=sys.stderr)
        return result.returncode
    print(f"PASS [close-story]: {result.message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
