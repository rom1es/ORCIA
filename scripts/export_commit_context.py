#!/usr/bin/env python3
"""Export a Git commit's full diff and full touched-file contents as deterministic Markdown."""

from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

FILE_START_MARKER = "===== FILE START ====="
FILE_END_MARKER = "===== FILE END ====="
DIFF_SECTION_MARKER = "===== DIFF ====="
CONTENT_SECTION_MARKER = "===== CONTENT ====="
BINARY_SKIP_MARKER = "[BINARY FILE SKIPPED]"
DELETED_MARKER = "[FILE DELETED IN THIS COMMIT]"
PURE_RENAME_MARKER = "[NO CONTENT DIFF — PURE RENAME OR MODE CHANGE]"

_BACKTICK_RUN_RE = re.compile(r"`+")
_BINARY_FILES_LINE_RE = re.compile(r"^Binary files ", re.MULTILINE)

_LANG_SPEC = (
    ".c:c .cc:cpp .cpp:cpp .css:css .go:go .h:c .hpp:cpp .html:html .java:java "
    ".js:javascript .json:json .jsx:jsx .md:markdown .mjs:javascript .py:python "
    ".pyi:python .rs:rust .sh:bash .sql:sql .toml:toml .ts:typescript .tsx:tsx "
    ".txt:text .xml:xml .yaml:yaml .yml:yaml"
)
_LANG_BY_EXT: dict[str, str] = dict(pair.split(":", 1) for pair in _LANG_SPEC.split())


class ExportError(RuntimeError):
    """Raised when git validation or artifact export fails."""


@dataclass(frozen=True)
class CommitMetadata:
    full_hash: str
    short_hash: str
    parents: tuple[str, ...]
    author: str
    date: str
    message: str


@dataclass(frozen=True)
class TouchedFile:
    status: str
    raw_status: str
    path: str
    old_path: str | None


@dataclass(frozen=True)
class FileSnapshot:
    entry: TouchedFile
    disposition: str
    content_block: str
    is_binary: bool


@dataclass(frozen=True)
class ExportResult:
    metadata: CommitMetadata
    included: tuple[TouchedFile, ...]
    excluded: tuple[TouchedFile, ...]
    diff_path: Path
    files_path: Path
    dry_run: bool


def _run_git(
    args: Sequence[str], *, cwd: Path, check: bool = True
) -> subprocess.CompletedProcess[bytes]:
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=False)
    if check and proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()
        raise ExportError(f"git {' '.join(args)} failed (exit {proc.returncode}): {stderr}")
    return proc


def _validate_repo_and_commit(repo_dir: Path, commit_ref: str) -> str:
    if not repo_dir.exists() or not repo_dir.is_dir():
        raise ExportError(f"Repository directory does not exist: '{repo_dir}'.")
    repo_check = _run_git(["rev-parse", "--git-dir"], cwd=repo_dir, check=False)
    if repo_check.returncode != 0:
        raise ExportError(f"Not inside a Git repository: '{repo_dir}'.")
    commit_check = _run_git(
        ["rev-parse", "--verify", "--quiet", f"{commit_ref}^{{commit}}"],
        cwd=repo_dir,
        check=False,
    )
    full_hash = commit_check.stdout.decode("utf-8", errors="replace").strip()
    if commit_check.returncode != 0 or not full_hash:
        raise ExportError(f"Error: invalid or unknown commit '{commit_ref}'.")
    return full_hash


def _read_commit_metadata(repo_dir: Path, full_hash: str) -> CommitMetadata:
    proc = _run_git(
        ["show", "-s", "--no-color", "--format=%H%x00%an <%ae>%x00%aI%x00%B", full_hash],
        cwd=repo_dir,
    )
    raw = proc.stdout.decode("utf-8", errors="replace")
    parts = raw.split("\x00", 3)
    if len(parts) != 4:
        raise ExportError(f"Unexpected git show format output for commit '{full_hash}'.")
    resolved_hash, author, date, message = parts
    parent_proc = _run_git(["rev-list", "--parents", "-n", "1", full_hash], cwd=repo_dir)
    parent_tokens = parent_proc.stdout.decode("utf-8", errors="replace").strip().split()
    parents = tuple(parent_tokens[1:])
    return CommitMetadata(
        full_hash=resolved_hash.strip(),
        short_hash=resolved_hash.strip()[:8],
        parents=parents,
        author=author.strip(),
        date=date.strip(),
        message=message.rstrip("\r\n"),
    )


_DIFF_TREE_BASE = tuple(
    [
        "-c",
        "core.quotepath=false",
        "diff-tree",
        "--root",
        "--no-commit-id",
        "-r",
        "-M",
        "-z",
        "--first-parent",
    ]
)


def _git_nul_tokens(repo_dir: Path, flag: str, full_hash: str) -> list[str]:
    proc = _run_git([*_DIFF_TREE_BASE, flag, full_hash], cwd=repo_dir)
    return [tok.decode("utf-8", errors="surrogateescape") for tok in proc.stdout.split(b"\x00")]


def _read_touched_files(repo_dir: Path, full_hash: str) -> list[TouchedFile]:
    tokens = _git_nul_tokens(repo_dir, "--name-status", full_hash)
    entries: list[TouchedFile] = []
    idx = 0
    while idx < len(tokens):
        raw_status = tokens[idx]
        idx += 1
        if not raw_status:
            continue
        status = raw_status[0]
        if status in {"R", "C"}:
            if idx + 1 >= len(tokens):
                break
            entries.append(TouchedFile(status, raw_status, tokens[idx + 1], tokens[idx]))
            idx += 2
        elif idx < len(tokens):
            entries.append(TouchedFile(status, raw_status, tokens[idx], None))
            idx += 1
        else:
            break
    entries.sort(key=lambda item: (item.path, item.status, item.old_path or ""))
    return entries


def _read_binary_paths(repo_dir: Path, full_hash: str) -> set[str]:
    tokens = _git_nul_tokens(repo_dir, "--numstat", full_hash)
    binaries: set[str] = set()
    idx = 0
    while idx < len(tokens):
        record = tokens[idx]
        idx += 1
        if not record:
            continue
        fields = record.split("\t", 2)
        if len(fields) != 3:
            continue
        added, deleted, path_part = fields
        if path_part == "":
            if idx + 1 >= len(tokens):
                break
            target_path = tokens[idx + 1]
            idx += 2
        else:
            target_path = path_part
        if added == "-" and deleted == "-":
            binaries.add(target_path)
    return binaries


def _normalize_pattern(pattern: str) -> str:
    norm = pattern.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def _matches_exclude(rel_path: str, patterns: Sequence[str]) -> bool:
    posix_path = PurePosixPath(rel_path)
    for raw_pat in patterns:
        pat = _normalize_pattern(raw_pat)
        if not pat:
            continue
        if fnmatch.fnmatchcase(rel_path, pat) or posix_path.match(pat):
            return True
        if "**/" in pat and fnmatch.fnmatchcase(rel_path, pat.replace("**/", "")):
            return True
    return False


def _fence_for(text: str, lang: str = "") -> str:
    runs = [len(match.group(0)) for match in _BACKTICK_RUN_RE.finditer(text)]
    fence = "`" * max(3, (max(runs) + 1) if runs else 3)
    body = text if (not text or text.endswith("\n")) else f"{text}\n"
    return f"{fence}{lang}\n{body}{fence}"


def _is_binary_bytes(data: bytes) -> str | None:
    if b"\x00" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _build_snapshot(
    repo_dir: Path, full_hash: str, entry: TouchedFile, binary_paths: set[str]
) -> FileSnapshot:
    if entry.status == "D":
        return FileSnapshot(entry, "deleted", DELETED_MARKER, entry.path in binary_paths)
    obj_proc = _run_git(["cat-file", "-t", f"{full_hash}:{entry.path}"], cwd=repo_dir, check=False)
    obj_type = obj_proc.stdout.decode("utf-8", errors="replace").strip()
    if obj_proc.returncode != 0 or obj_type != "blob":
        label = obj_type or "unknown"
        return FileSnapshot(
            entry, f"non-blob ({label})", f"[NON-BLOB ENTRY SKIPPED: {label}]", False
        )
    decoded = _is_binary_bytes(_run_git(["show", f"{full_hash}:{entry.path}"], cwd=repo_dir).stdout)
    if decoded is None:
        return FileSnapshot(entry, "binary", BINARY_SKIP_MARKER, True)
    lang = _LANG_BY_EXT.get(PurePosixPath(entry.path).suffix.lower(), "")
    return FileSnapshot(entry, "text", _fence_for(decoded, lang), False)


def _read_file_diff(
    repo_dir: Path, metadata: CommitMetadata, snapshot: FileSnapshot, binary_paths: set[str]
) -> str:
    entry = snapshot.entry
    if snapshot.is_binary or entry.path in binary_paths:
        return BINARY_SKIP_MARKER
    if entry.old_path is not None and metadata.parents:
        cmd = [
            *["--literal-pathspecs", "diff", "--no-color", "--no-ext-diff"],
            f"{metadata.parents[0]}:{entry.old_path}",
            f"{metadata.full_hash}:{entry.path}",
        ]
        empty_marker = PURE_RENAME_MARKER
    else:
        base = "--literal-pathspecs diff-tree --root --no-commit-id -p --first-parent"
        cmd = [
            *f"{base} --no-color --no-ext-diff --no-renames".split(),
            metadata.full_hash,
            "--",
            entry.path,
        ]
        empty_marker = "[NO CONTENT DIFF]"
    diff_text = _run_git(cmd, cwd=repo_dir).stdout.decode("utf-8", errors="replace")
    if not diff_text.strip():
        return empty_marker
    if "GIT binary patch" in diff_text or _BINARY_FILES_LINE_RE.search(diff_text):
        return BINARY_SKIP_MARKER
    return _fence_for(diff_text, "diff")


def _render_header(
    title: str,
    metadata: CommitMetadata,
    snapshots: Sequence[FileSnapshot],
    excluded: Sequence[TouchedFile],
    exclude_patterns: Sequence[str],
) -> list[str]:
    parents_str = ", ".join(metadata.parents) if metadata.parents else "(none — root commit)"
    excludes_str = ", ".join(exclude_patterns) if exclude_patterns else "(none)"
    summary = [
        f"- `{s.entry.status}` `{s.entry.path}`"
        f"{f' <- `{s.entry.old_path}`' if s.entry.old_path is not None else ''} ({s.disposition})"
        for s in snapshots
    ] or ["- *(no included files)*"]
    lines = [
        f"# {title} ({metadata.short_hash})",
        "",
        f"- **Commit:** `{metadata.full_hash}`",
        f"- **Short-Hash:** `{metadata.short_hash}`",
        f"- **Parents:** {parents_str}",
        f"- **Author:** {metadata.author}",
        f"- **Date:** {metadata.date}",
        f"- **Exclude-Patterns:** {excludes_str}",
        "",
        "## Commit Message",
        "",
        _fence_for(metadata.message, "text"),
        "",
        f"## Files Summary ({len(snapshots)})",
        "",
        *summary,
    ]
    if excluded:
        lines += ["", f"## Excluded Files ({len(excluded)})", ""]
        lines += [f"- `{e.status}` `{e.path}`" for e in excluded]
    return [*lines, ""]


def _render_file_block(entry: TouchedFile, section_marker: str, body: str) -> list[str]:
    prev = [f"Previous-Path: {entry.old_path}"] if entry.old_path is not None else []
    return [
        FILE_START_MARKER,
        f"Path: {entry.path}",
        *prev,
        f"Status: {entry.status}",
        section_marker,
        body,
        FILE_END_MARKER,
        "",
    ]


def export_commit_context(
    commit_ref: str = "HEAD",
    out_dir: Path = Path("dist/commit-context"),
    exclude_patterns: Sequence[str] = (),
    *,
    dry_run: bool = False,
    repo_dir: Path | None = None,
) -> ExportResult:
    resolved = (repo_dir or Path.cwd()).resolve()
    full_hash = _validate_repo_and_commit(resolved, commit_ref)
    meta = _read_commit_metadata(resolved, full_hash)
    touched = _read_touched_files(resolved, full_hash)
    binaries = _read_binary_paths(resolved, full_hash)
    included = [e for e in touched if not _matches_exclude(e.path, exclude_patterns)]
    excluded = [e for e in touched if _matches_exclude(e.path, exclude_patterns)]
    diff_path, files_path = (
        out_dir / f"{meta.short_hash}_diff.md",
        out_dir / f"{meta.short_hash}_files.md",
    )
    if not dry_run:
        snaps = [_build_snapshot(resolved, full_hash, e, binaries) for e in included]
        d_lines = _render_header("Commit Context — Diff", meta, snaps, excluded, exclude_patterns)
        f_lines = _render_header(
            "Commit Context — Full Files", meta, snaps, excluded, exclude_patterns
        )
        for snap in snaps:
            d_body = _read_file_diff(resolved, meta, snap, binaries)
            d_lines += _render_file_block(snap.entry, DIFF_SECTION_MARKER, d_body)
            f_lines += _render_file_block(snap.entry, CONTENT_SECTION_MARKER, snap.content_block)
        out_dir.mkdir(parents=True, exist_ok=True)
        diff_path.write_text("\n".join(d_lines), encoding="utf-8", newline="\n")
        files_path.write_text("\n".join(f_lines), encoding="utf-8", newline="\n")
    return ExportResult(meta, tuple(included), tuple(excluded), diff_path, files_path, dry_run)


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("commit", nargs="?", default="HEAD", help="Git ref (default: HEAD).")
    p.add_argument("--out-dir", type=Path, default=Path("dist/commit-context"))
    p.add_argument("--exclude", action="append", default=[], metavar="GLOB")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--repo", type=Path, default=None)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        result = export_commit_context(
            commit_ref=args.commit,
            out_dir=args.out_dir,
            exclude_patterns=tuple(args.exclude),
            dry_run=bool(args.dry_run),
            repo_dir=args.repo,
        )
    except ExportError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    mode_label = "DRY RUN — no files written" if result.dry_run else "Export complete"
    print(f"{mode_label} for commit {result.metadata.short_hash} ({result.metadata.full_hash})")
    print(f"Included files: {len(result.included)} | Excluded files: {len(result.excluded)}")
    print(f"Diff artifact: {result.diff_path}")
    print(f"Files artifact: {result.files_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
