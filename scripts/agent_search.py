#!/usr/bin/env python3
"""Bounded repository search excluding `.rgignore`, dist/generated bundles, and lockfiles."""

from __future__ import annotations

import argparse
import fnmatch
import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.agent_check_lib.bounded_exec import _truncate_line  # noqa: E402

DEFAULT_MAX_LINES = 40
HARD_MAX_LINES = 80
DEFAULT_MAX_COLS = 200
BUILTIN_EXCLUDES: tuple[str, ...] = (
    "apps/web/dist/",
    "packages/*/dist/",
    "packages/api-client/src/generated/",
    "pnpm-lock.yaml",
    "uv.lock",
    ".tmp/",
    ".gitnexus/",
    ".agent_check/",
    ".venv/",
    "node_modules/",
    ".git/",
    "__pycache__/",
    ".pytest_cache/",
    ".mypy_cache/",
    ".ruff_cache/",
    ".orcia-run/",
    ".next/",
    ".turbo/",
    "mutants/",
    "audit-artifacts/",
    "playwright-report/",
    "test-results/",
    "coverage/",
    ".hypothesis/",
)


def load_ignore_patterns(root: Path) -> list[str]:
    """Combine built-in exclusions with `.rgignore` entries under `root`."""
    patterns: list[str] = list(BUILTIN_EXCLUDES)
    rgignore = root / ".rgignore"
    if not rgignore.is_file():
        return patterns
    for raw in rgignore.read_text(encoding="utf-8", errors="replace").splitlines():
        if (cleaned := raw.strip()) and not cleaned.startswith("#") and cleaned not in patterns:
            patterns.append(cleaned)
    return patterns


def _is_excluded(rel_posix: str, name: str, *, is_dir: bool, patterns: Sequence[str]) -> bool:
    parts = rel_posix.split("/")
    dir_parts = parts if is_dir else parts[:-1]
    for raw_pat in patterns:
        dir_only, pat = raw_pat.endswith("/"), raw_pat.rstrip("/")
        if not pat:
            continue
        if dir_only:
            if "/" in pat:
                if (
                    rel_posix == pat
                    or rel_posix.startswith(f"{pat}/")
                    or fnmatch.fnmatch(rel_posix, pat)
                    or fnmatch.fnmatch(rel_posix, f"{pat}/*")
                ):
                    return True
            elif any(fnmatch.fnmatch(part, pat) for part in dir_parts):
                return True
            continue
        if "/" in pat:
            if rel_posix.startswith(f"{pat}/") or fnmatch.fnmatch(rel_posix, pat):
                return True
        elif fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_posix, pat):
            return True
    return False


def _rel_posix(path: Path, root: Path, fallback: str) -> str:
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return fallback


def search_repo(
    *,
    pattern: str,
    root: Path,
    paths: Sequence[str] | None = None,
    max_lines: int = DEFAULT_MAX_LINES,
    max_cols: int = DEFAULT_MAX_COLS,
    fixed_strings: bool = False,
) -> list[str]:
    """Search non-excluded text files under `root` and return bounded `path:line:text` hits."""
    resolved_root = root.resolve()
    patterns = load_ignore_patterns(resolved_root)
    capped_lines = min(max(1, max_lines), HARD_MAX_LINES)
    compiled = re.compile(re.escape(pattern) if fixed_strings else pattern)
    search_roots = [resolved_root / p for p in paths] if paths else [resolved_root]
    hits: list[str] = []

    def _scan_file(file_path: Path, rel_posix: str) -> bool:
        try:
            raw = file_path.read_bytes()
        except OSError:
            return False
        if b"\x00" in raw[:2048]:
            return False
        for lineno, line in enumerate(raw.decode("utf-8", errors="replace").splitlines(), start=1):
            if compiled.search(line):
                hits.append(_truncate_line(f"{rel_posix}:{lineno}:{line}", max_cols))
                if len(hits) >= capped_lines:
                    return True
        return False

    for target in search_roots:
        if not target.exists():
            continue
        if target.is_file():
            rel = _rel_posix(target, resolved_root, target.name)
            if not _is_excluded(rel, target.name, is_dir=False, patterns=patterns) and _scan_file(
                target, rel
            ):
                return hits
            continue
        rel_target = _rel_posix(target, resolved_root, ".")
        if rel_target != "." and _is_excluded(
            rel_target, target.name, is_dir=True, patterns=patterns
        ):
            continue
        for dirpath, dirnames, filenames in os.walk(target):
            current = Path(dirpath)
            rel_dir = _rel_posix(current, resolved_root, ".")
            prefix = "" if rel_dir == "." else f"{rel_dir}/"
            dirnames[:] = sorted(
                d
                for d in dirnames
                if not _is_excluded(f"{prefix}{d}", d, is_dir=True, patterns=patterns)
            )
            for fname in sorted(filenames):
                rel_file = f"{prefix}{fname}"
                if not _is_excluded(
                    rel_file, fname, is_dir=False, patterns=patterns
                ) and _scan_file(current / fname, rel_file):
                    return hits
    return hits


_USAGE_EXAMPLE = (
    'Example: .venv/bin/python scripts/agent_search.py --pattern "<regex>" --path <subpath>'
)


class _SearchArgumentParser(argparse.ArgumentParser):
    """ArgumentParser subclass emitting a single-line canonical usage example on error."""

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        sys.stderr.write(f"{_USAGE_EXAMPLE}\n")
        self.exit(2, f"{self.prog}: error: {message}\n")


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for bounded repo search."""
    parser = _SearchArgumentParser(prog="agent_search.py")
    parser.add_argument(
        "pattern_pos",
        nargs="?",
        default=None,
        help="Regex (or literal with --fixed-strings).",
    )
    parser.add_argument(
        "--pattern",
        "--regex",
        dest="pattern_flag",
        default=None,
        help="Regex (or literal with --fixed-strings).",
    )
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root.")
    parser.add_argument("--path", nargs="*", default=None, help="Optional relative subpath(s).")
    parser.add_argument("--max-lines", type=int, default=DEFAULT_MAX_LINES)
    parser.add_argument("--max-cols", type=int, default=DEFAULT_MAX_COLS)
    parser.add_argument("--fixed-strings", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if (
        args.pattern_pos is not None
        and args.pattern_flag is not None
        and args.pattern_pos != args.pattern_flag
    ):
        parser.error("conflicting patterns provided as positional argument and --pattern/--regex")
    pattern = args.pattern_flag if args.pattern_flag is not None else args.pattern_pos
    if pattern is None:
        parser.error("a search pattern is required (positional, --pattern, or --regex)")
    if hits := search_repo(
        pattern=pattern,
        root=args.root,
        paths=args.path,
        max_lines=args.max_lines,
        max_cols=args.max_cols,
        fixed_strings=bool(args.fixed_strings),
    ):
        print("\n".join(hits))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
