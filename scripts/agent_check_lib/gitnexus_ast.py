"""Local stdlib `.py`/`.ts`/`.tsx` AST 1-hop import graph for GitNexus fallback & dirty overlay."""

from __future__ import annotations

import ast
import os
import posixpath
import re
import time
from collections.abc import Mapping
from contextlib import suppress
from pathlib import Path

from scripts.agent_check_lib.guardrails_config import is_diff_excluded

_CODE_EXTS: tuple[str, ...] = (".py", ".ts", ".tsx")
_SKIP_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".agent_check",
        "dist",
        "build",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".next",
        "coverage",
        ".turbo",
        "archive-v6",
    }
)
_TS_IMPORT_RE = re.compile(
    r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]"""
    r"""|import\s*\(\s*['"]([^'"]+)['"]\s*\)|require\s*\(\s*['"]([^'"]+)['"]\s*\)"""
)


def sanitize_repo_rel_path(raw: str, *, repo_root: Path | None = None) -> str | None:
    """Normalize repo-relative POSIX path and reject empty, '.', '..', or escaping paths."""
    norm = raw.strip().replace("\\", "/")
    while norm.startswith("./") or norm.startswith("/"):
        norm = norm[2:] if norm.startswith("./") else norm.lstrip("/")
    if not norm:
        return None
    collapsed = posixpath.normpath(norm)
    if collapsed in {"", "."} or collapsed == ".." or collapsed.startswith("../"):
        return None
    if repo_root is not None:
        try:
            resolved_root = repo_root.resolve()
            if not (resolved_root / collapsed).resolve().is_relative_to(resolved_root):
                return None
        except OSError:
            return None
    return collapsed


def is_source_code_file(rel: str, diff_excludes: tuple[str, ...]) -> bool:
    """Return True if `rel` is a non-test, non-excluded `.py`/`.ts`/`.tsx` source file."""
    if not rel or sanitize_repo_rel_path(rel) != rel:
        return False
    if not rel.endswith(_CODE_EXTS) or is_diff_excluded(rel, diff_excludes):
        return False
    if rel.startswith(("tests/", "test/")) or "/tests/" in rel or "/test/" in rel:
        return False
    if posixpath.basename(rel).startswith("test_"):
        return False
    return not rel.endswith((".test.ts", ".test.tsx", ".spec.ts", ".spec.tsx"))


def _build_indexes(
    repo_root: Path, diff_excludes: tuple[str, ...]
) -> tuple[list[str], dict[str, str], set[str]]:
    all_files: list[str] = []
    for cur_root, dirs, filenames in os.walk(repo_root):
        dirs[:] = [d for d in dirs if d not in _SKIP_DIRS and not d.startswith(".")]
        cur = Path(cur_root)
        for fn in filenames:
            if fn.endswith(_CODE_EXTS):
                rel = (cur / fn).relative_to(repo_root).as_posix()
                if is_source_code_file(rel, diff_excludes):
                    all_files.append(rel)
    all_files.sort()

    py_index: dict[str, str] = {}
    ts_files: set[str] = set()
    for rel in all_files:
        if not rel.endswith(".py"):
            ts_files.add(rel)
            continue
        no_ext = rel[:-3]
        mod_rel = no_ext[:-9] if no_ext.endswith("/__init__") else no_ext
        cands = [mod_rel]
        if "/src/" in mod_rel:
            cands.append(mod_rel.split("/src/", 1)[1])
        elif mod_rel.startswith("src/"):
            cands.append(mod_rel[4:])
        parts = mod_rel.split("/")
        if len(parts) >= 2 and parts[0] in {"packages", "apps"}:
            cands.append("/".join(parts[1:]))
        if len(parts) >= 3 and parts[0] in {"packages", "apps"}:
            cands.append("/".join(parts[2:]))
        for cand in cands:
            if dotted := cand.replace("/", "."):
                py_index.setdefault(dotted, rel)
    return all_files, py_index, ts_files


def _extract_py_imports(text: str, rel_path: str, py_index: Mapping[str, str]) -> set[str]:
    try:
        tree = ast.parse(text, filename=rel_path)
    except (SyntaxError, ValueError):
        return set()
    pkg_parts, refs = rel_path.split("/")[:-1], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                for cand in (a.name, a.name.rsplit(".", 1)[0]):
                    if t := py_index.get(cand):
                        refs.add(t)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                base = node.module or ""
            elif node.level - 1 <= len(pkg_parts):
                pfx = ".".join(pkg_parts[: len(pkg_parts) - (node.level - 1)])
                mod = node.module or ""
                base = f"{pfx}.{mod}" if (pfx and mod) else (mod or pfx)
            else:
                continue
            if base and (t := py_index.get(base)):
                refs.add(t)
            for a in node.names:
                sub = f"{base}.{a.name}" if base else a.name
                if a.name != "*" and (t := py_index.get(sub)):
                    refs.add(t)
    refs.discard(rel_path)
    return refs


def _extract_ts_imports(text: str, rel_path: str, ts_files: set[str]) -> set[str]:
    refs: set[str] = set()
    for m in _TS_IMPORT_RE.finditer(text):
        spec = m.group(1) or m.group(2) or m.group(3) or ""
        if spec.startswith(("./", "../")):
            bases = [posixpath.normpath(posixpath.join(posixpath.dirname(rel_path), spec))]
        elif spec.startswith("@/"):
            bases = [f"apps/web/src/{spec[2:]}", f"src/{spec[2:]}"]
        else:
            continue
        for b in bases:
            stem = b[:-3] if b.endswith(".js") else (b[:-4] if b.endswith(".jsx") else b)
            cands = (
                b,
                f"{stem}.ts",
                f"{stem}.tsx",
                f"{stem}/index.ts",
                f"{stem}/index.tsx",
            )
            if hit := next((c for c in cands if c in ts_files and c != rel_path), None):
                refs.add(hit)
                break
    return refs


def compute_ast_edges(
    repo_root: Path,
    seed_files: tuple[str, ...],
    *,
    diff_excludes: tuple[str, ...],
    dirty_only: tuple[str, ...] | None = None,
    deadline: float | None = None,
) -> tuple[set[str], set[str]]:
    """Return `(callers, callees)` 1-hop source sets using stdlib Python AST & TS import regex."""
    all_files, py_index, ts_files = _build_indexes(repo_root, diff_excludes)
    seed_set = set(seed_files)

    def _imports(rel: str, txt: str) -> set[str]:
        if rel.endswith(".py"):
            return _extract_py_imports(txt, rel, py_index)
        return _extract_ts_imports(txt, rel, ts_files)

    callees: set[str] = set()
    for s in seed_files:
        if (dirty_only is None or s in dirty_only) and (repo_root / s).is_file():
            with suppress(OSError):
                callees.update(_imports(s, (repo_root / s).read_text("utf-8", "replace")))

    seed_dirs = {posixpath.dirname(s) for s in seed_files}
    seed_tokens = {
        posixpath.basename(posixpath.dirname(s))
        if posixpath.splitext(posixpath.basename(s))[0] in {"__init__", "index"}
        else posixpath.splitext(posixpath.basename(s))[0]
        for s in seed_files
    } - {""}
    callers: set[str] = set()
    for idx, cand in enumerate(dirty_only if dirty_only is not None else tuple(all_files)):
        if deadline is not None and idx % 32 == 0 and time.monotonic() >= deadline:
            break
        if cand in seed_set or not (repo_root / cand).is_file():
            continue
        try:
            text = (repo_root / cand).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        near = posixpath.dirname(cand) in seed_dirs or any(t in text for t in seed_tokens)
        if near and (_imports(cand, text) & seed_set):
            callers.add(cand)
    return callers - seed_set, callees - seed_set
