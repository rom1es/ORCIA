"""Resolve `--story <path>` targets, query terms, and `story_id` for `scripts/scout_pack.py`."""

from __future__ import annotations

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
