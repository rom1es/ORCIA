"""JSONL transcript discovery helpers for `agent_token_report.py` (`T-D9`)."""

from __future__ import annotations

import contextlib
import json
import re
import sqlite3
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

from scripts.agent_check_lib.token_kpi import (
    extract_parent_from_text,
    normalize_conv_ids,
    resolve_report_conv_ids,
)
from scripts.agent_check_lib.workflow_discovery import discover_workflow_children


def _conv_id_from_path(jsonl_path: Path) -> str:
    if jsonl_path.stem.startswith("transcript"):
        if (
            jsonl_path.parent.name == "logs"
            and len(jsonl_path.parents) >= 3
            and jsonl_path.parents[1].name == ".system_generated"
        ):
            return jsonl_path.parents[2].name
        return jsonl_path.parent.name
    return jsonl_path.stem


def _read_head_lines(path: Path, max_lines: int = 5) -> list[str]:
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        return [line.rstrip("\r\n") for _, line in zip(range(max_lines), fh, strict=False)]


def _extract_parent_from_head(path: Path) -> str | None:
    own_id = _conv_id_from_path(path)
    for line_idx, raw in enumerate(_read_head_lines(path, max_lines=3)):
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if (
            isinstance(rec, dict)
            and rec.get("type") == "SYSTEM_MESSAGE"
            and rec.get("step_index", line_idx) == 0
        ):
            parent = extract_parent_from_text(str(rec.get("content") or ""), own_id)
            if parent:
                return parent
    return None


def _pick_dir_transcript(logs_dir: Path) -> Path | None:
    if not logs_dir.is_dir():
        return None
    for name in ("transcript_full.jsonl", "transcript.jsonl"):
        if (cand := logs_dir / name).is_file():
            return cand
    return None


def _canonical_transcripts(tdir: Path) -> list[Path]:
    selected: list[Path] = []
    fallback_dirs: list[Path] = []
    for entry in sorted(tdir.iterdir()):
        if entry.is_file() and entry.suffix == ".jsonl" and "chunks" not in entry.parts:
            selected.append(entry)
        elif entry.is_dir() and entry.name != "chunks":
            pick = _pick_dir_transcript(entry / ".system_generated" / "logs")
            pick = pick or _pick_dir_transcript(entry)
            if pick is not None:
                selected.append(pick)
            else:
                fallback_dirs.append(entry)
    if fallback_dirs:
        by_parent: dict[Path, dict[str, Path]] = defaultdict(dict)
        for sub in fallback_dirs:
            for cand in sorted(sub.rglob("*.jsonl")):
                if "chunks" not in cand.parts:
                    by_parent[cand.parent][cand.name] = cand
        for names in (by_parent[p] for p in sorted(by_parent)):
            pick = names.get("transcript_full.jsonl") or names.get("transcript.jsonl")
            selected.extend([pick] if pick else names.values())
    return selected


def _matches_transcript(path: Path, *, story: str | None, convs: list[str]) -> bool:
    posix = path.as_posix()
    if convs and not any(c in posix for c in convs):
        return False
    if not story:
        return True
    low = story.lower()
    norm_story = low.replace(".", "-")
    if low in posix.lower() or norm_story in posix.lower().replace(".", "-"):
        return True
    head_low = "\n".join(_read_head_lines(path, max_lines=50)).lower()
    return low in head_low or norm_story in head_low.replace(".", "-")


def discover_transcript_files(
    tdir: Path,
    *,
    story: str | None = None,
    convs: Sequence[str] | None = None,
    include_subagents: bool = True,
    subagent_window_s: float | None = 48 * 3600.0,
) -> list[Path]:
    """Locate canonical transcript JSONLs, optionally expanding spawned subagent transcripts."""
    if not tdir.is_dir():
        return []
    conv_filters = normalize_conv_ids(convs)
    canonical = _canonical_transcripts(tdir)
    matched = [p for p in canonical if _matches_transcript(p, story=story, convs=conv_filters)]
    if not include_subagents or not matched or (not conv_filters and not story):
        return matched
    cutoff = (
        min(p.stat().st_mtime for p in matched) - subagent_window_s
        if subagent_window_s is not None
        else None
    )
    matched_set = set(matched)
    parent_map = {
        p: _extract_parent_from_head(p)
        for p in canonical
        if p not in matched_set and (cutoff is None or p.stat().st_mtime >= cutoff)
    }
    known_ids = set(conv_filters) | {_conv_id_from_path(p) for p in matched}
    changed = True
    while changed:
        changed = False
        for cand, parent_id in parent_map.items():
            if cand in matched_set or not parent_id:
                continue
            if any(k == parent_id or k in parent_id for k in known_ids):
                matched_set.add(cand)
                known_ids.add(_conv_id_from_path(cand))
                changed = True
    return [p for p in canonical if p in matched_set]


def _head_matches_project(path: Path, pid: str) -> bool:
    try:
        head = _read_head_lines(path, max_lines=50)
    except OSError:
        return False
    pid_re = re.compile(rf"(?<![a-z0-9_-]){re.escape(pid.lower())}(?![a-z0-9_-])")
    for raw in head:
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError:
            rec = None
        if isinstance(rec, dict):
            val = rec.get("project_id") or rec.get("projectId")
            if isinstance(val, str) and val.strip():
                if val.strip() == pid:
                    return True
                continue
        if pid_re.search(raw.lower()):
            return True
    return False


def resolve_project_conv_ids(
    project_id: str,
    *,
    tdir: Path,
    summaries_db: Path | None = None,
) -> list[str]:
    """Resolve all conversation IDs belonging to `project_id` via SQLite or JSONL fallback."""
    pid = project_id.strip()
    if not pid:
        return []
    db_candidates = (
        [summaries_db]
        if summaries_db is not None
        else [tdir / "conversation_summaries.db", tdir.parent / "conversation_summaries.db"]
    )
    db_path = next((c for c in db_candidates if c.is_file()), None)
    if db_path is not None:
        found: list[str] = []
        try:
            with contextlib.closing(
                sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
            ) as conn:
                rows = conn.execute(
                    "SELECT conversation_id FROM conversation_summaries WHERE project_id = ?",
                    (pid,),
                ).fetchall()
                found.extend(str(row[0]).strip() for row in rows if row and row[0])
        except sqlite3.Error:
            found = []
        if found:
            return normalize_conv_ids(found)
    if not tdir.is_dir():
        return []
    return normalize_conv_ids(
        [
            _conv_id_from_path(p)
            for p in _canonical_transcripts(tdir)
            if _head_matches_project(p, pid)
        ]
    )


DEFAULT_ANTIGRAVITY_BRAIN_REL = Path(".gemini") / "antigravity" / "brain"


def default_transcripts_dir() -> Path | None:
    """Return `~/.gemini/antigravity/brain` when it exists as a directory, else `None`."""
    fallback = Path.home() / DEFAULT_ANTIGRAVITY_BRAIN_REL
    return fallback if fallback.is_dir() else None


def resolve_transcripts_dir(
    cli_dir: str | None,
    env_dir: str | None,
    *,
    has_explicit_target: bool = False,
    plan_path: Path | None = None,
    env_conv_id: str | None = None,
) -> Path | None:
    """Resolve transcripts dir from CLI/env or `~/.gemini/antigravity/brain`."""
    raw = (cli_dir or env_dir or "").strip()
    if raw:
        return Path(raw).expanduser()
    if has_explicit_target or plan_path is not None or bool((env_conv_id or "").strip()):
        return default_transcripts_dir()
    return None


def exclude_active_conversation(
    conv_ids: Sequence[str],
    *,
    active_conv_id: str | None,
    tdir: Path | None = None,
) -> tuple[list[str], str | None]:
    """Exclude `active_conv_id` and its spawned subagent IDs from `conv_ids`."""
    ids = list(conv_ids)
    active = (active_conv_id or "").strip()
    if not active or not ids:
        return ids, None
    excluded = {active}
    id_set = set(ids)
    if tdir is not None and tdir.is_dir():
        parent_by_id: dict[str, str] = {}
        for path in _canonical_transcripts(tdir):
            cid = _conv_id_from_path(path)
            if cid in id_set and cid not in excluded:
                parent = _extract_parent_from_head(path)
                if parent:
                    parent_by_id[cid] = parent
        changed = True
        while changed:
            changed = False
            for cid, parent in parent_by_id.items():
                if cid in excluded:
                    continue
                if any(ex == parent or ex in parent for ex in excluded):
                    excluded.add(cid)
                    changed = True
    filtered = [cid for cid in ids if cid not in excluded]
    return filtered, (active if len(filtered) < len(ids) else None)


def resolve_target_transcripts(
    tdir: Path,
    *,
    raw_convs: Sequence[str] | None,
    plan_path: Path | None,
    env_conv_id: str | None,
    project_id: str | None = None,
    summaries_db: Path | None = None,
    story: str | None = None,
    include_subagents: bool = True,
) -> tuple[list[str], list[Path]]:
    """Resolve target conversation IDs and matching transcript files."""
    if project_id:
        proj_convs = resolve_project_conv_ids(project_id, tdir=tdir, summaries_db=summaries_db)
        convs = resolve_report_conv_ids(
            [*proj_convs, *(raw_convs or ())], plan_path=plan_path, env_conv_id=None
        )
        files = (
            discover_transcript_files(
                tdir, story=story, convs=convs, include_subagents=include_subagents
            )
            if convs
            else []
        )
        return convs, files
    convs = resolve_report_conv_ids(raw_convs, plan_path=plan_path, env_conv_id=env_conv_id)
    if not convs:
        return [], []
    return convs, discover_transcript_files(
        tdir, story=story, convs=convs, include_subagents=include_subagents
    )


def resolve_target_transcripts_with_workflow(
    tdir: Path,
    *,
    raw_convs: Sequence[str] | None,
    plan_path: Path | None,
    env_conv_id: str | None,
    project_id: str | None = None,
    summaries_db: Path | None = None,
    story: str | None = None,
    include_subagents: bool = True,
    include_workflow_children: bool = True,
) -> tuple[list[str], list[Path], list[str]]:
    """Resolve target transcripts plus orphan `run_workflow` `self` children when present."""
    if project_id:
        convs, files = resolve_target_transcripts(
            tdir,
            raw_convs=raw_convs,
            plan_path=plan_path,
            env_conv_id=env_conv_id,
            project_id=project_id,
            summaries_db=summaries_db,
            story=story,
            include_subagents=include_subagents,
        )
        return convs, files, []
    explicit_convs = resolve_report_conv_ids(raw_convs, plan_path=plan_path, env_conv_id=None)
    seed_convs = resolve_report_conv_ids(raw_convs, plan_path=plan_path, env_conv_id=env_conv_id)
    if not seed_convs:
        return [], [], []
    active_id = (env_conv_id or "").strip()
    exclude_active = (
        active_id
        if (active_id and explicit_convs and active_id not in set(explicit_convs))
        else None
    )
    wf_children: list[str] = []
    if include_workflow_children:
        seed_files = discover_transcript_files(
            tdir, story=story, convs=seed_convs, include_subagents=False
        )
        db_candidates = (
            [summaries_db]
            if summaries_db is not None
            else [tdir / "conversation_summaries.db", tdir.parent / "conversation_summaries.db"]
        )
        db_path = next((c for c in db_candidates if c.is_file()), None)
        exclude_ids = [*seed_convs, *([exclude_active] if exclude_active else [])]
        wf_children = discover_workflow_children(
            seed_files, db_path=db_path, exclude_conv_ids=exclude_ids
        )
    merged_convs = normalize_conv_ids([*seed_convs, *wf_children])
    files = discover_transcript_files(
        tdir, story=story, convs=merged_convs, include_subagents=include_subagents
    )
    if exclude_active and files:
        active_tree = set(
            discover_transcript_files(tdir, convs=[exclude_active], include_subagents=True)
        )
        files = [p for p in files if p not in active_tree]
    return merged_convs, files, wf_children
