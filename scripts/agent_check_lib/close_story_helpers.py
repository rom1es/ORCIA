"""Helpers for `close_story.py` pre-checks, telemetry defaults, and coverage recovery."""

from __future__ import annotations

import argparse
import os
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.coverage_gate import (
    _resolve_branch_touched_files,
    build_diff_cover_patch,
)
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.gate_contracts import resolve_gate_mypy_targets
from scripts.agent_check_lib.receipts import BounceDecision, evaluate_bounce_rule
from scripts.agent_check_lib.runner_exec import CommandResult
from scripts.agent_check_lib.static_gates import resolve_ts_packages
from scripts.agent_check_lib.token_discovery import default_transcripts_dir
from scripts.agent_check_lib.token_kpi import (
    extract_conv_ids_field,
    normalize_conv_ids,
    validate_conv_id_list,
)


def sync_tlr_readme_if_present(repo_root: Path) -> None:
    """Regenerate the TLR index README when a TLR report directory exists."""
    from scripts import generate_tlr_index

    tlr_dir = repo_root / "docs" / "implementation-artifacts" / "tech-lead-reports"
    if tlr_dir.is_dir() and (
        any(tlr_dir.glob("*-tech-lead-report.md")) or (tlr_dir / "README.md").is_file()
    ):
        generate_tlr_index.run(tlr_dir)


def resolve_close_transcripts_dir(transcripts_dir: str | None) -> str | None:
    """Resolve transcripts dir from CLI, env, or existing default brain dir, else `None`."""
    if transcripts_dir is not None and transcripts_dir.strip():
        return transcripts_dir.strip()
    env_dir = os.environ.get("ORCIA_TRANSCRIPTS_DIR", "").strip()
    if env_dir:
        return env_dir
    default_dir = default_transcripts_dir()
    return str(default_dir) if default_dir is not None else None


def resolve_exec_conv_ids(
    conv: str | Sequence[str] | None,
    *,
    frontmatter: Mapping[str, Any] | None = None,
) -> list[str]:
    """Resolve execution conv IDs from frontmatter `exec_conv_ids`, `--conv`, or env."""
    fm_exec = extract_conv_ids_field(frontmatter, "exec_conv_ids") if frontmatter else []
    exec_list = [conv] if isinstance(conv, str) else list(conv or [])
    cli_or_env = (
        normalize_conv_ids(exec_list)
        if exec_list
        else normalize_conv_ids(os.environ.get("ANTIGRAVITY_CONVERSATION_ID"))
    )
    return normalize_conv_ids([*fm_exec, *cli_or_env])


def validate_frontmatter_conv_ids(
    frontmatter: Mapping[str, Any],
    *,
    require_plan_conv_id: bool,
) -> list[str]:
    """Validate `plan_conv_id` (when required) and optional `exec_conv_ids` frontmatter."""
    errors: list[str] = []
    if require_plan_conv_id:
        errors.extend(
            validate_conv_id_list(
                extract_conv_ids_field(frontmatter, "plan_conv_id"),
                field_name="plan_conv_id",
                required=True,
            )
        )
    errors.extend(
        validate_conv_id_list(
            extract_conv_ids_field(frontmatter, "exec_conv_ids"),
            field_name="exec_conv_ids",
            required=False,
        )
    )
    return errors


def merge_close_conv_ids(
    frontmatter: Mapping[str, Any],
    conv: str | Sequence[str] | None,
) -> list[str]:
    """Merge deduplicated `plan_conv_id`, `exec_conv_ids`, and CLI/env conv IDs."""
    return normalize_conv_ids(
        [
            *extract_conv_ids_field(frontmatter, "plan_conv_id"),
            *resolve_exec_conv_ids(conv, frontmatter=frontmatter),
        ]
    )


def resolve_plan_arg(repo_root: Path, plan_path: Path) -> str:
    """Return repo-relative POSIX path for `plan_path` when inside `repo_root`."""
    try:
        return plan_path.relative_to(repo_root).as_posix()
    except ValueError:
        return str(plan_path)


def resolve_close_touched_files(repo_root: Path, *, base_rev: str | None) -> list[str]:
    """Return changed worktree and branch files vs `base_rev`, failing open to `[]`."""
    try:
        return _resolve_branch_touched_files(repo_root, base_rev=base_rev)
    except (OSError, ValueError):
        return []


def build_fast_precheck_steps(
    env_info: ToolchainEnv, *, base_rev: str | None
) -> list[tuple[str, list[str]]]:
    """Build fast touched `mypy --strict` and impacted `ts-typecheck:<pkg>` steps."""
    root = env_info.repo_root
    touched = resolve_close_touched_files(root, base_rev=base_rev)
    if not touched:
        return []
    steps: list[tuple[str, list[str]]] = []
    mypy_targets = resolve_gate_mypy_targets(root, "post-worker", touched, None)
    if mypy_targets:
        steps.append(("mypy", [str(env_info.mypy_bin), "--strict", *mypy_targets]))
    for pkg_name in resolve_ts_packages(root, touched, force_all=False):
        steps.append(
            (f"ts-typecheck:{pkg_name}", [env_info.pnpm_bin, "--filter", pkg_name, "typecheck"])
        )
    return steps


def has_python_diff_vs_base(repo_root: Path, *, base_rev: str) -> bool:
    """Return True when the repo has Python diff hunks relative to `base_rev`."""
    if not (repo_root / ".git").exists():
        return False
    try:
        return build_diff_cover_patch(
            repo_root,
            out_path=repo_root / ".agent_check" / "diff_cover.patch",
            base_rev=base_rev,
        )
    except (OSError, ValueError):
        return True  # fail closed when `.git` exists so coverage recovery still runs


def has_active_bounce_state(repo_root: Path) -> bool:
    """Return True when `.agent_check/state/last_failure.json` triggers bounce mode."""
    return evaluate_bounce_rule(repo_root).mode != BounceDecision.NONE


def has_non_empty_coverage_xml(repo_root: Path) -> bool:
    """Return True when `.agent_check/coverage.xml` exists and is non-empty."""
    cov_xml = repo_root / ".agent_check" / "coverage.xml"
    return cov_xml.is_file() and cov_xml.stat().st_size > 0


def needs_full_no_skip_for_coverage(repo_root: Path, *, base_rev: str) -> bool:
    """Return True when Python changes require `full --no-skip` due to bounce or missing XML."""
    if not has_python_diff_vs_base(repo_root, base_rev=base_rev):
        return False
    return has_active_bounce_state(repo_root) or not has_non_empty_coverage_xml(repo_root)


def needs_coverage_xml_recovery(repo_root: Path, *, base_rev: str) -> bool:
    """Return True when Python changes lack a non-empty `coverage.xml` before `pre-merge`."""
    return has_python_diff_vs_base(repo_root, base_rev=base_rev) and not (
        has_non_empty_coverage_xml(repo_root)
    )


def format_step_failure(detail_source: CommandResult, prefix: str) -> str:
    """Format a compact single-line tail for a failed `close-story` command."""
    detail = (detail_source.stderr or detail_source.stdout).strip().splitlines()
    tail = f": {detail[-1]}" if detail else ""
    return f"{prefix} exited {detail_source.returncode}{tail}"


def build_close_story_parser(default_root: Path) -> argparse.ArgumentParser:
    """Build the CLI argument parser for `agent_check.py close-story`."""
    parser = argparse.ArgumentParser(
        prog="agent_check.py close-story",
        description="Run deterministic story closure (`ruff-check` through `site:check`).",
    )
    parser.add_argument("--plan", type=Path, required=True, help="Path to `<leaf-stem>-plan.md`.")
    parser.add_argument("--story", default=None, help="Optional story ID for TLR & telemetry.")
    parser.add_argument("--domain", default="General (feature)", help="Domain label for TLR.")
    parser.add_argument("--conv", action="append", default=[], help="Root conv UUID(s).")
    parser.add_argument("--transcripts-dir", default=None, help="Override transcripts dir.")
    parser.add_argument("--mutmut-results", type=Path, default=None, help="Optional mutmut JSON.")
    parser.add_argument("--base-rev", default=None, help="Override `baseline_revision` SHA.")
    parser.add_argument("--date", default=None, help="Override TLR date (`YYYY-MM-DD`).")
    parser.add_argument("--no-skip", action="store_true", default=False, help="Disable reuse.")
    parser.add_argument("--root", type=Path, default=default_root, help="Repository root path.")
    return parser


def build_full_step_cmd(env_info: ToolchainEnv, *, base_rev: str, no_skip: bool) -> list[str]:
    """Construct the `agent_check.py full` CLI invocation for `close-story`."""
    cmd = [
        str(env_info.python_bin),
        "scripts/agent_check.py",
        "full",
        "--base-rev",
        base_rev,
        "--skip-docs-site",
    ]
    if no_skip:
        cmd.append("--no-skip")
    return cmd
