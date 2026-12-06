"""Pytest plugin fixing repo-relative nodeids when mutmut runs from `<pkg>/mutants/`."""

from __future__ import annotations

import os
from pathlib import Path

_OPTIONS_WITH_VALUE: frozenset[str] = frozenset(
    {
        "-c",
        "-o",
        "-p",
        "-k",
        "-m",
        "--rootdir",
        "--junitxml",
        "--basetemp",
        "--confcutdir",
        "--maxfail",
    }
)


def _extract_rootdir(args: list[str]) -> str | None:
    rootdir: str | None = None
    skip_next = False
    for idx, arg in enumerate(args):
        if skip_next:
            skip_next = False
            continue
        if arg.startswith("--rootdir="):
            rootdir = arg.split("=", 1)[1]
        elif arg == "--rootdir" and idx + 1 < len(args):
            rootdir = args[idx + 1]
            skip_next = True
    return rootdir


def pytest_load_initial_conftests(early_config: object, parser: object, args: list[str]) -> None:
    """Rewrite repo-relative test paths/nodeids relative to `cwd` when `--rootdir` differs."""
    del early_config, parser
    raw_rootdir = _extract_rootdir(args)
    if not raw_rootdir or raw_rootdir == ".":
        return

    root = Path(raw_rootdir).resolve()
    cwd = Path.cwd().resolve()
    if root == cwd or not root.is_dir():
        return

    skip_next = False
    for idx, arg in enumerate(list(args)):
        if skip_next:
            skip_next = False
            continue
        if arg in _OPTIONS_WITH_VALUE:
            skip_next = True
            continue
        if arg.startswith("-"):
            continue

        head, sep, tail = arg.partition("::")
        if not head or Path(head).exists():
            continue
        candidate = root / head
        if candidate.exists():
            rel = os.path.relpath(candidate, cwd)
            args[idx] = f"{rel}{sep}{tail}" if sep else rel
