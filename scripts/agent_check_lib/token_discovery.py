"""JSONL transcript discovery helpers for `agent_token_report.py` (`T-D9`)."""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

from scripts.agent_check_lib.token_kpi import extract_parent_from_text, normalize_conv_ids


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
