"""Git lineage and gate/telemetry artifact loaders for `generate_story_tlr.py`."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_TEST_PREFIXES: tuple[str, ...] = ("tests/", "apps/web/e2e/")


class TlrValidationError(ValueError):
    """Raised when required TLR lineage inputs fail validation."""


@dataclass(frozen=True, slots=True)
class FileChange:
    """Single changed file record derived from `git diff`."""

    path: str
    action: str
    added: int
    deleted: int


@dataclass(frozen=True, slots=True)
class GitLineage:
    """Deterministic Git commit and diff summary from `<base_rev>..HEAD`."""

    commits: tuple[str, ...]
    files: tuple[FileChange, ...]
    test_diff_stat: str
    test_files_added: int
    test_files_removed: int


def load_and_validate_gate_verdict(
    path: Path | None, *, allow_partial: bool
) -> tuple[dict[str, Any] | None, list[str]]:
    """Load and validate `.agent_check/gate_verdict.json` fail-closed."""
    if path is None or not path.is_file():
        if allow_partial:
            return None, []
        return None, [f"Missing pre-merge gate verdict: {path}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [] if allow_partial else [f"Invalid gate verdict JSON ({path}): {exc}"]
    if not isinstance(data, dict):
        return None, [] if allow_partial else [f"Gate verdict must be a JSON object: {path}"]

    errors: list[str] = []
    if not allow_partial:
        if data.get("profile") != "pre-merge":
            errors.append(f"Gate verdict profile must be 'pre-merge', got {data.get('profile')!r}.")
        if data.get("passed") is not True:
            errors.append("Gate verdict failed (`passed != true`).")
        if data.get("worker_claim_contradicted") is True:
            errors.append("Gate verdict has `worker_claim_contradicted == true`.")
    return data, errors


def load_optional_json(path: Path | None) -> dict[str, Any] | None:
    """Load an optional JSON object if present, returning `None` otherwise."""
    if path is None or not path.is_file():
        return None
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _run_git(repo_root: Path, args: list[str]) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=repo_root, capture_output=True, text=True, check=False
    )
    return proc.stdout if proc.returncode == 0 else ""


def _normalize_rel_path(path: str) -> str:
    norm = path.strip().replace("\\", "/")
    while norm.startswith("./") or norm.startswith("/"):
        norm = norm[2:] if norm.startswith("./") else norm.lstrip("/")
    return norm


def _is_excluded(rel_path: str, excluded: frozenset[str]) -> bool:
    return rel_path in excluded or rel_path.startswith(".agent_check/")


def _count_untracked_lines(path: Path) -> int:
    if not path.is_file():
        return 0
    raw = path.read_bytes()
    if b"\x00" in raw:
        return 0
    return len(raw.splitlines())


def _list_untracked_files(repo_root: Path, excluded: frozenset[str]) -> list[str]:
    out = _run_git(
        repo_root, ["-c", "core.quotepath=false", "ls-files", "--others", "--exclude-standard"]
    )
    found = {
        norm
        for ln in out.splitlines()
        if (norm := _normalize_rel_path(ln)) and not _is_excluded(norm, excluded)
    }
    return sorted(found)


def _has_uncommitted_changes(
    repo_root: Path, excluded: frozenset[str], untracked: list[str]
) -> bool:
    if untracked:
        return True
    for args in (
        ["-c", "core.quotepath=false", "diff", "--name-only", "HEAD"],
        ["-c", "core.quotepath=false", "diff", "--cached", "--name-only"],
    ):
        for ln in _run_git(repo_root, args).splitlines():
            norm = _normalize_rel_path(ln)
            if norm and not _is_excluded(norm, excluded):
                return True
    return False


def collect_git_lineage(
    repo_root: Path,
    base_rev: str,
    *,
    allow_partial: bool,
    head_rev: str = "HEAD",
    exclude_paths: Collection[str] = (),
) -> GitLineage:
    """Collect commits and file change stats between `base_rev` and `head_rev`.

    When `head_rev == "HEAD"` and uncommitted (staged, unstaged, or untracked non-ignored)
    changes exist outside `exclude_paths` and `.agent_check/`, file stats and test deltas are
    computed against `base_rev` including working-tree changes and untracked files.
    """
    rev = base_rev.strip()
    head = head_rev.strip() or "HEAD"
    if not rev or rev.upper() == "NO_VCS":
        if not allow_partial:
            raise TlrValidationError("Missing valid `baseline_revision` (got empty or NO_VCS).")
        return GitLineage(
            commits=(), files=(), test_diff_stat="", test_files_added=0, test_files_removed=0
        )

    if not (repo_root / ".git").exists():
        return GitLineage(
            commits=(), files=(), test_diff_stat="", test_files_added=0, test_files_removed=0
        )

    rev_range = f"{rev}..{head}"
    commits = tuple(
        ln.strip()
        for ln in _run_git(repo_root, ["log", "--format=%h", rev_range]).splitlines()
        if ln.strip()
    )
    excluded = frozenset(norm for p in exclude_paths if (norm := _normalize_rel_path(p)))
    untracked: list[str] = []
    use_worktree = False
    if head == "HEAD":
        untracked = _list_untracked_files(repo_root, excluded)
        use_worktree = _has_uncommitted_changes(repo_root, excluded, untracked)

    diff_target = rev if use_worktree else rev_range
    numstat: dict[str, tuple[int, int]] = {}
    for ln in _run_git(
        repo_root, ["-c", "core.quotepath=false", "diff", "--numstat", diff_target]
    ).splitlines():
        parts = ln.split("\t")
        if len(parts) >= 3:
            add_n = int(parts[0]) if parts[0].isdigit() else 0
            del_n = int(parts[1]) if parts[1].isdigit() else 0
            numstat[_normalize_rel_path(parts[-1])] = (add_n, del_n)

    action_map = {"A": "Created", "M": "Modified", "D": "Deleted"}
    files: list[FileChange] = []
    seen_paths: set[str] = set()
    added_tests = 0
    removed_tests = 0
    for ln in _run_git(
        repo_root, ["-c", "core.quotepath=false", "diff", "--name-status", diff_target]
    ).splitlines():
        parts = ln.split("\t")
        if len(parts) < 2:
            continue
        code = parts[0].strip()
        fpath = _normalize_rel_path(parts[-1])
        if use_worktree and _is_excluded(fpath, excluded):
            continue
        action = "Refactored" if code.startswith("R") else action_map.get(code[:1], "Modified")
        add_n, del_n = numstat.get(fpath, (0, 0))
        files.append(FileChange(path=fpath, action=action, added=add_n, deleted=del_n))
        seen_paths.add(fpath)
        if fpath.startswith(_TEST_PREFIXES):
            if code == "A":
                added_tests += 1
            elif code == "D":
                removed_tests += 1

    untracked_test_lines: list[str] = []
    if use_worktree:
        for rel in untracked:
            if rel in seen_paths:
                continue
            line_count = _count_untracked_lines(repo_root / rel)
            files.append(FileChange(path=rel, action="Created", added=line_count, deleted=0))
            if rel.startswith(_TEST_PREFIXES):
                added_tests += 1
                bars = "+" * min(line_count, 20)
                untracked_test_lines.append(f" {rel} | {line_count} {bars}".rstrip())
        files.sort(key=lambda fc: fc.path)

    test_stat = _run_git(
        repo_root,
        [
            "-c",
            "core.quotepath=false",
            "diff",
            "--stat",
            diff_target,
            "--",
            "tests/",
            "apps/web/e2e/",
        ],
    ).strip()
    if use_worktree and untracked_test_lines:
        test_stat = "\n".join(part for part in (test_stat, *untracked_test_lines) if part)
    return GitLineage(
        commits=commits,
        files=tuple(files),
        test_diff_stat=test_stat,
        test_files_added=added_tests,
        test_files_removed=removed_tests,
    )
