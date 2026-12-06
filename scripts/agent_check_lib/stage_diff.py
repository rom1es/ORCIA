"""Deterministic workspace-local filtered diff staging for BMAD review lenses."""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from scripts.agent_check_lib.changes import normalize_rel_posix_path
from scripts.agent_check_lib.guardrails_config import load_guardrails_config

_GLOB_CHARS = ("*", "?", "[")
PLANNING_ARTIFACT_EXCLUDES: tuple[str, ...] = (
    "docs/implementation-artifacts/bmad/**/tickets/*-plan.md",
    "docs/implementation-artifacts/bmad/**/tickets/*-claims.md",
    "docs/implementation-artifacts/tech-lead-reports/**",
)


@dataclass(frozen=True, slots=True)
class StageDiffResult:
    """Result metadata for a staged filtered unified diff."""

    out_path: Path
    base_sha: str
    excludes: tuple[str, ...]
    untracked_files: tuple[str, ...]
    byte_size: int


def _run_git(repo_root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )


def _resolve_base_commit(repo_root: Path, base_rev: str) -> str:
    cleaned = base_rev.strip()
    if not cleaned or cleaned.upper() == "NO_VCS":
        raise ValueError(f"Invalid --base revision: {base_rev!r}")
    proc = _run_git(repo_root, ["rev-parse", "--verify", f"{cleaned}^{{commit}}"])
    sha = proc.stdout.strip()
    if proc.returncode != 0 or not sha:
        detail = proc.stderr.strip() or f"unresolvable revision {base_rev!r}"
        raise ValueError(f"Invalid --base revision: {detail}")
    return sha


def build_exclude_pathspecs(excludes: Iterable[str]) -> list[str]:
    """Convert `diff_excludes` globs/paths into deduplicated Git exclude pathspecs."""
    specs: list[str] = [":(top,exclude).agent_check"]
    seen: set[str] = set(specs)
    for raw in excludes:
        cleaned = normalize_rel_posix_path(raw)
        if not cleaned or cleaned == ".":
            continue
        if any(ch in cleaned for ch in _GLOB_CHARS):
            spec = f":(top,glob,exclude){cleaned}"
        else:
            stripped = cleaned.rstrip("/")
            if not stripped:
                continue
            spec = f":(top,exclude){stripped}"
        if spec not in seen:
            seen.add(spec)
            specs.append(spec)
    return specs


def _diff_untracked_file(repo_root: Path, rel_path: str) -> str:
    proc = _run_git(repo_root, ["diff", "--no-index", "--", "/dev/null", rel_path])
    out = proc.stdout or ""
    if not out:
        return (
            f"diff --git a/{rel_path} b/{rel_path}\n"
            "new file mode 100644\n"
            "--- /dev/null\n"
            f"+++ b/{rel_path}\n"
        )
    old_hdr = f"diff --git a/dev/null b/{rel_path}"
    new_hdr = f"diff --git a/{rel_path} b/{rel_path}"
    return out.replace(old_hdr, new_hdr)


def stage_filtered_diff(
    repo_root: Path,
    *,
    base_rev: str,
    out_path: Path | None = None,
    config_path: Path | None = None,
    include_planning_artifacts: bool = False,
) -> StageDiffResult:
    """Write a filtered unified diff since `base_rev` under `.agent_check/tmp/`."""
    resolved_root = repo_root.resolve()
    base_sha = _resolve_base_commit(resolved_root, base_rev)
    cfg = load_guardrails_config(resolved_root, config_path=config_path)
    effective_excludes = (
        cfg.diff_excludes
        if include_planning_artifacts
        else (*cfg.diff_excludes, *PLANNING_ARTIFACT_EXCLUDES)
    )

    if out_path is None:
        target_path = resolved_root / ".agent_check" / "tmp" / f"diff-{base_sha[:12]}.diff"
    else:
        target_path = out_path if out_path.is_absolute() else (resolved_root / out_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    pathspecs = build_exclude_pathspecs(effective_excludes)
    diff_proc = _run_git(resolved_root, ["diff", base_sha, "--", ".", *pathspecs])
    if diff_proc.returncode != 0:
        msg = diff_proc.stderr.strip() or f"git diff failed (exit {diff_proc.returncode})"
        raise ValueError(msg)

    chunks: list[str] = []
    if diff_proc.stdout.strip():
        chunks.append(diff_proc.stdout.rstrip("\n"))

    try:
        target_rel: str | None = target_path.resolve().relative_to(resolved_root).as_posix()
    except ValueError:
        target_rel = None

    ls_proc = _run_git(
        resolved_root, ["ls-files", "--others", "--exclude-standard", "--", ".", *pathspecs]
    )
    if ls_proc.returncode != 0:
        raise ValueError(
            ls_proc.stderr.strip() or f"git ls-files failed (exit {ls_proc.returncode})"
        )

    untracked: list[str] = []
    for raw_line in sorted(ls_proc.stdout.splitlines()):
        rel = raw_line.strip()
        if not rel or rel.startswith(".agent_check/") or rel == target_rel:
            continue
        if (resolved_root / rel).is_file():
            untracked.append(rel)
            untracked_chunk = _diff_untracked_file(resolved_root, rel).rstrip("\n")
            if untracked_chunk:
                chunks.append(untracked_chunk)

    payload = "\n".join(chunks) + "\n" if chunks else ""
    encoded = payload.encode("utf-8")
    target_path.write_bytes(encoded)
    return StageDiffResult(
        out_path=target_path.resolve(),
        base_sha=base_sha,
        excludes=effective_excludes,
        untracked_files=tuple(untracked),
        byte_size=len(encoded),
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `scripts/agent_check.py stage-diff`."""
    parser = argparse.ArgumentParser(
        prog="agent_check.py stage-diff",
        description="Stage a filtered workspace-local unified diff under .agent_check/tmp/.",
    )
    parser.add_argument(
        "--base",
        "--base-rev",
        dest="base",
        required=True,
        help="Base Git revision SHA/ref to diff from.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional output diff path; defaults to .agent_check/tmp/diff-<short_sha>.diff.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Repository root path.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Optional explicit guardrails TOML config path.",
    )
    parser.add_argument(
        "--include-planning-artifacts",
        action="store_true",
        help="Include BMAD plan/claims docs and Tech Lead Reports in the staged diff.",
    )
    args = parser.parse_args(argv)
    try:
        result = stage_filtered_diff(
            args.root,
            base_rev=args.base,
            out_path=args.out,
            config_path=args.config,
            include_planning_artifacts=bool(args.include_planning_artifacts),
        )
    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"FAIL [stage-diff]: {exc}", file=sys.stderr)
        return 1
    print(str(result.out_path))
    return 0
