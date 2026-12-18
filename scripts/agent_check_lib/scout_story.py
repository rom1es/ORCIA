"""Resolve `--story <path>` targets, query terms, and `story_id` for `scripts/scout_pack.py`."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.changes import normalize_rel_posix_path
from scripts.preflight_story_scope import extract_story_paths
from scripts.tlr_generator_lib.parsers import parse_yaml_frontmatter

_TARGET_SECTION_RE = re.compile(r"^##\s+(?:Target Files|Scope)\b", re.IGNORECASE)
_FENCE_RE = re.compile(r"^\s*(?:```|~~~)")
_PATH_EXT_RE = re.compile(r"\.[A-Za-z][A-Za-z0-9]{0,9}$")
_ROOT_FILENAMES: frozenset[str] = frozenset(
    {"AGENTS.md", "GEMINI.md", "README.md", "pyproject.toml", "package.json"}
)
TS_EXPORT_RE = re.compile(
    r"^\s*export\s+(?:default\s+)?(?:async\s+)?"
    r"(?:function|const|class|interface|type|enum)\s+([A-Za-z0-9_]+)"
)


@dataclass(frozen=True, slots=True)
class SymbolSlice:
    """Compact symbol and 1-based line-range entry for scout pack manifests."""

    path: str
    start: int
    end: int
    symbol: str


def extract_py_symbol_slices(
    path: Path, rel_path: str, *, limit: int = 18
) -> tuple[int, list[SymbolSlice]]:
    """Extract top-level Python classes, direct methods, and functions with exact line ranges."""
    text = path.read_text(encoding="utf-8", errors="replace")
    line_count = len(text.splitlines())
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError:
        return line_count, [SymbolSlice(rel_path, 1, max(1, line_count), "<syntax-error>")]
    slices: list[SymbolSlice] = []
    for node in tree.body:
        if len(slices) >= limit:
            break
        if isinstance(node, ast.ClassDef):
            end = node.end_lineno or node.lineno
            slices.append(SymbolSlice(rel_path, node.lineno, end, f"class {node.name}"))
            for child in node.body:
                if len(slices) >= limit:
                    break
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and not (
                    child.name.startswith("__") and child.name.endswith("__")
                ):
                    c_end = child.end_lineno or child.lineno
                    slices.append(
                        SymbolSlice(rel_path, child.lineno, c_end, f"{node.name}.{child.name}")
                    )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("__") and node.name.endswith("__"):
                continue
            end = node.end_lineno or node.lineno
            prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
            slices.append(SymbolSlice(rel_path, node.lineno, end, f"{prefix} {node.name}"))
    return line_count, slices


def _find_ts_symbol_end(lines: list[str], start_line: int, max_line: int) -> int:
    brace_depth = 0
    paren_depth = 0
    saw_brace = False
    saw_paren = False
    for lineno in range(start_line, max_line + 1):
        line = lines[lineno - 1]
        for ch in line:
            if ch == "{":
                brace_depth += 1
                saw_brace = True
            elif ch == "}":
                brace_depth = max(0, brace_depth - 1)
            elif ch == "(":
                paren_depth += 1
                saw_paren = True
            elif ch == ")":
                paren_depth = max(0, paren_depth - 1)
        if saw_brace and brace_depth == 0:
            return lineno
        if not saw_brace and saw_paren and paren_depth == 0:
            return lineno
        if not saw_brace and not saw_paren and line.strip().endswith(";"):
            return lineno
    return start_line


def extract_ts_symbol_slices(
    path: Path, rel_path: str, *, limit: int = 18
) -> tuple[int, list[SymbolSlice]]:
    """Extract top-level TypeScript/TSX exports with brace/paren-balanced line ranges."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    hits: list[tuple[int, str]] = []
    for idx, line in enumerate(lines, start=1):
        match = TS_EXPORT_RE.match(line)
        if match:
            hits.append((idx, match.group(1)))
            if len(hits) >= limit:
                break
    slices: list[SymbolSlice] = []
    total = len(lines)
    for idx, (start_line, name) in enumerate(hits):
        max_line = hits[idx + 1][0] - 1 if idx + 1 < len(hits) else total
        end_line = min(max_line, max(start_line, _find_ts_symbol_end(lines, start_line, max_line)))
        slices.append(SymbolSlice(rel_path, start_line, end_line, f"export {name}"))
    return total, slices


def format_symbol_manifest_table(slices: list[SymbolSlice]) -> list[str]:
    """Format extracted symbol slices into a compact Markdown `path:start-end` manifest table."""
    if not slices:
        return []
    return [
        "",
        "### Symbol & Line-Range Manifest",
        "| Slice (`path:start-end`) | Symbol |",
        "| :--- | :--- |",
        *(f"| `{s.path}:{s.start}-{s.end}` | `{s.symbol}` |" for s in slices),
    ]


def _format_py_sig(node: ast.FunctionDef | ast.AsyncFunctionDef, *, owner: str = "") -> str:
    args = ast.unparse(node.args)
    ret = f" -> {ast.unparse(node.returns)}" if node.returns is not None else ""
    if owner:
        prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
        return f"{prefix}{owner}.{node.name}({args}){ret}"
    kw = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    return f"{kw} {node.name}({args}){ret}"


def extract_interface_signatures(path: Path, rel_path: str = "", *, limit: int = 12) -> list[str]:
    """Extract compact interface signatures for `.py`, `.ts`, or `.tsx` neighbor files."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    sigs: list[str] = []
    if path.suffix == ".py":
        try:
            tree = ast.parse(text, filename=rel_path or str(path))
        except (SyntaxError, ValueError):
            return []
        for node in tree.body:
            if len(sigs) >= limit:
                break
            if isinstance(node, ast.ClassDef):
                bases = f"({', '.join(ast.unparse(b) for b in node.bases)})" if node.bases else ""
                sigs.append(f"class {node.name}{bases}")
                for child in node.body:
                    if len(sigs) >= limit:
                        break
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        is_dunder = child.name.startswith("__") and child.name.endswith("__")
                        if is_dunder and child.name != "__init__":
                            continue
                        sigs.append(_format_py_sig(child, owner=node.name))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("__") and node.name.endswith("__"):
                    continue
                sigs.append(_format_py_sig(node))
        return sigs
    if path.suffix in {".ts", ".tsx"}:
        for raw_line in text.splitlines():
            if not TS_EXPORT_RE.match(raw_line):
                continue
            sig = " ".join(raw_line.strip().split())
            if " => {" in sig:
                sig = sig.split(" => {", 1)[0].strip() + " => ..."
            elif sig.endswith("{"):
                sig = sig[:-1].rstrip()
            sigs.append(sig[:117] + "..." if len(sig) > 120 else sig)
            if len(sigs) >= limit:
                break
        return sigs
    return []


class ScoutStoryError(ValueError):
    """Raised when `--story` cannot be resolved or yields zero target files."""


@dataclass(frozen=True, slots=True)
class StoryScoutInputs:
    """Resolved deterministic inputs extracted from a story/plan Markdown file."""

    story_id: str
    story_source: str
    targets: list[str]
    queries: list[str]


def _sanitize_story_id(raw: str) -> str:
    cleaned = re.sub(r"[^a-z0-9._-]+", "-", raw.strip().lower()).strip("-._")
    return cleaned or "story"


def _as_str_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def _extract_path_like(raw: str, *, require_path_shape: bool) -> str | None:
    cleaned = raw.strip().strip("`'\"")
    if not cleaned or any(ch.isspace() for ch in cleaned):
        return None
    if cleaned.startswith(("http://", "https://", "file://", "#")):
        return None
    norm = normalize_rel_posix_path(cleaned)
    if not norm or norm.endswith("/") or "*" in norm or "?" in norm:
        return None
    if not require_path_shape or "/" in norm:
        return norm
    if norm in _ROOT_FILENAMES or _PATH_EXT_RE.search(norm):
        return norm
    return None


def _extract_target_sections(body: str) -> str:
    captured: list[str] = []
    in_target = False
    in_fence = False
    for line in body.splitlines():
        if _FENCE_RE.match(line):
            in_fence = not in_fence
        if not in_fence and line.startswith("## "):
            in_target = bool(_TARGET_SECTION_RE.match(line))
            continue
        if in_target:
            captured.append(line)
    return "\n".join(captured)


def resolve_story_scout_inputs(
    story_path: Path, *, repo_root: Path | None = None
) -> StoryScoutInputs:
    """Parse story frontmatter and `## Target Files`/`## Scope` sections into scout inputs."""
    root = (repo_root or Path.cwd()).resolve()
    resolved = story_path if story_path.is_absolute() else (root / story_path)
    if not resolved.is_file():
        raise ScoutStoryError(
            f"Story file not found: {story_path}. "
            "Usage: .venv/bin/python scripts/scout_pack.py --story <path-to-story.md>"
        )

    text = resolved.read_text(encoding="utf-8", errors="replace")
    fm, body = parse_yaml_frontmatter(text)

    raw_sid = fm.get("story_id")
    if raw_sid not in (None, "", False) and not isinstance(raw_sid, bool):
        story_id = _sanitize_story_id(str(raw_sid))
    else:
        # Touch `id`/`ticket` metadata only as query/fallback context; derive ID from stem.
        _ = (fm.get("id"), fm.get("ticket"))
        story_id = _sanitize_story_id(resolved.stem.removesuffix("-plan"))

    targets: set[str] = set()
    for entry in _as_str_list(fm.get("context")):
        if norm := _extract_path_like(entry, require_path_shape=False):
            targets.add(norm)
    for entry in _as_str_list(fm.get("depends_on")):
        if norm := _extract_path_like(entry, require_path_shape=True):
            targets.add(norm)

    section_text = _extract_target_sections(body)
    if section_text:
        extracted, _ = extract_story_paths(section_text)
        for item in extracted:
            if norm := _extract_path_like(item, require_path_shape=False):
                targets.add(norm)

    if not targets:
        raise ScoutStoryError(
            f"No target files resolved from story: {story_path}. "
            "Add repo-relative paths in YAML `context:` or a `## Target Files` / `## Scope` "
            "section, or pass `--targets ...`."
        )

    queries: list[str] = []
    seen_queries: set[str] = set()
    for term in (
        *_as_str_list(fm.get("title")),
        *_as_str_list(fm.get("covers")),
        *_as_str_list(fm.get("depends_on")),
    ):
        if term not in seen_queries:
            seen_queries.add(term)
            queries.append(term)

    resolved_abs = resolved.resolve()
    story_source = (
        resolved_abs.relative_to(root).as_posix()
        if resolved_abs.is_relative_to(root)
        else resolved.as_posix()
    )
    return StoryScoutInputs(
        story_id=story_id,
        story_source=story_source,
        targets=sorted(targets),
        queries=queries,
    )
