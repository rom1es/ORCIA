"""KPI extraction helpers for dev-only `agent_token_report.py` (`ORC-01`)."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from scripts.tlr_generator_lib.parsers import parse_yaml_frontmatter

PARENT_SENDER_RE = re.compile(r"\bsender=([0-9a-fA-F-]{8,})(?=\s|$)")
CREATED_SUBAGENT_RE = re.compile(r'"conversationId"\s*:\s*"([^"]+)"')
REUSED_TURN_GAP_SECONDS = 300.0
WRITE_TOOLS = frozenset(
    {
        "write_file",
        "edit_file",
        "replace_file_content",
        "multi_replace_file_content",
        "write_to_file",
    }
)
READ_TOOLS = frozenset({"read_file", "view_file"})


class KpiStatsLike(Protocol):
    """Minimal stats contract read/updated by `token_kpi` helpers."""

    conv_id: str
    parent_conv_id: str | None
    edit_file_failure_count: int
    parent_message_turns: int
    has_reused_turn_gap: bool
    step_index_inversions: int
    subagent_invocations: dict[str, int]
    read_paths: set[str]


def unwrap_json_str(raw: Any) -> str:
    """Unwrap JSON-quoted string values (e.g. `'"/abs/path.py"'` -> `/abs/path.py`)."""
    if raw is None:
        return ""
    text = str(raw).strip()
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        try:
            decoded = json.loads(text)
            if isinstance(decoded, str):
                return decoded.strip()
        except json.JSONDecodeError:
            return text[1:-1].strip()
    return text


def coerce_line_int(raw: Any) -> int | None:
    """Coerce int or stringified integer line bounds (`"150"` -> `150`), rejecting bools."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str):
        text = unwrap_json_str(raw)
        if text and (text.isdigit() or (len(text) > 1 and text[0] in "+-" and text[1:].isdigit())):
            return int(text)
    return None


def compute_cross_conversation_rereads(stats_list: Sequence[KpiStatsLike]) -> tuple[int, int]:
    """Return `(cross_conversation_reread_count, affected_file_count)` across conversations."""
    convs_by_path: dict[str, set[str]] = defaultdict(set)
    for stats in stats_list:
        for path in stats.read_paths:
            convs_by_path[path].add(stats.conv_id)
    affected_files = sum(1 for convs in convs_by_path.values() if len(convs) > 1)
    reread_count = sum(len(convs) - 1 for convs in convs_by_path.values() if len(convs) > 1)
    return reread_count, affected_files


def is_test_path(path_str: str) -> bool:
    """Return True when `path_str` refers to a test module or directory."""
    norm = path_str.replace("\\", "/")
    return any(x in f"/{norm}" for x in ("/tests/", "/__tests__/", ".test.", ".spec.")) or (
        norm.rsplit("/", 1)[-1].startswith("test_")
    )


def is_docs_path(path_str: str) -> bool:
    """Return True when `path_str` refers to documentation or agent instruction files."""
    norm = path_str.replace("\\", "/")
    return any(x in f"/{norm}" for x in ("/docs/", "/.agents/")) or norm.rsplit("/", 1)[-1] in {
        "AGENTS.md",
        "CLAUDE.md",
    }


def first_val(mapping: Mapping[str, Any], *keys: str) -> Any:
    """Return the first non-None value for `keys` in `mapping`."""
    return next((mapping[k] for k in keys if mapping.get(k) is not None), None)


def parse_iso_timestamp(raw: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp string into a UTC-normalized `datetime`."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def extract_record_timestamp(rec: Mapping[str, Any]) -> datetime | None:
    """Extract and parse a record timestamp from common transcript fields."""
    return parse_iso_timestamp(first_val(rec, "created_at", "timestamp", "ts", "time"))


def extract_parent_from_text(text: str, own_conv_id: str) -> str | None:
    """Extract `sender=<id>` excluding self and `<id>/task-N` task notifications."""
    match = PARENT_SENDER_RE.search(text)
    if not match:
        return None
    sender_id = match.group(1)
    return sender_id if sender_id != own_conv_id else None


def is_edit_file_failure(rec: Mapping[str, Any]) -> bool:
    """Return True for `GENERIC` `ERROR` rows from failed `edit_file` calls."""
    if rec.get("type") != "GENERIC":
        return False
    if str(rec.get("status") or "").upper() != "ERROR":
        return False
    msg = f"{rec.get('error') or ''}\n{rec.get('content') or ''}".lower()
    return "target content not found" in msg or "no edits were applied" in msg


def extract_created_subagent_id(rec: Mapping[str, Any]) -> str | None:
    """Extract spawned subagent `conversationId` from `invoke_subagent` `GENERIC` output."""
    if rec.get("type") != "GENERIC":
        return None
    content = str(rec.get("content") or "")
    if "Created the following subagent:" not in content:
        return None
    match = CREATED_SUBAGENT_RE.search(content)
    return match.group(1).strip() if match else None


def extract_send_message_recipient(
    tool_name: str,
    args: Mapping[str, Any],
    *,
    own_conv_id: str,
    parent_conv_id: str | None,
) -> str | None:
    """Extract subagent `Recipient` for `send_message` calls, ignoring self and parent."""
    if tool_name.strip().lower() != "send_message":
        return None
    recipient = str(first_val(args, "Recipient", "recipient") or "").strip()
    if not recipient or recipient in (own_conv_id, parent_conv_id):
        return None
    return recipient


def record_non_llm_kpi_signals(
    rec: Mapping[str, Any],
    stats: KpiStatsLike,
    last_turn_ts: datetime | None,
) -> datetime | None:
    """Update edit-error, spawned-subagent, and turn-gap KPIs from a transcript row."""
    if is_edit_file_failure(rec):
        stats.edit_file_failure_count += 1
    created_sub = extract_created_subagent_id(rec)
    if created_sub and created_sub != stats.conv_id and created_sub != stats.parent_conv_id:
        stats.subagent_invocations[created_sub] += 1
    if stats.parent_conv_id is None:
        return last_turn_ts

    rec_type = rec.get("type")
    is_turn_event = False
    if rec_type == "SYSTEM_MESSAGE":
        sender_id = extract_parent_from_text(str(rec.get("content") or ""), stats.conv_id)
        if sender_id == stats.parent_conv_id:
            stats.parent_message_turns += 1
            is_turn_event = True
    elif rec_type == "USER_INPUT":
        is_turn_event = True
    if not is_turn_event:
        return last_turn_ts

    ts = extract_record_timestamp(rec)
    if ts is None:
        return last_turn_ts
    if last_turn_ts is not None and (ts - last_turn_ts).total_seconds() >= REUSED_TURN_GAP_SECONDS:
        stats.has_reused_turn_gap = True
    return ts


def count_reused_worker_sessions(stats_list: Sequence[KpiStatsLike]) -> int:
    """Count unique subagent sessions invoked >1 time or resumed after a >=5 min gap."""
    root_ids = {s.conv_id for s in stats_list if s.parent_conv_id is None}
    reused: set[str] = set()
    for stats in stats_list:
        for sub_id, count in stats.subagent_invocations.items():
            if count > 1 and sub_id not in root_ids:
                reused.add(sub_id)
        if stats.parent_conv_id is not None and (
            stats.parent_message_turns > 1 or stats.has_reused_turn_gap
        ):
            reused.add(stats.conv_id)
    return len(reused)


def normalize_conv_ids(raw_convs: str | Sequence[str] | None) -> list[str]:
    """Split comma-separated `--conv` values, strip whitespace, and deduplicate in order."""
    if raw_convs is None:
        return []
    items = [raw_convs] if isinstance(raw_convs, str) else list(raw_convs)
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        for part in str(item).split(","):
            clean = part.strip()
            if clean and clean not in seen:
                seen.add(clean)
                result.append(clean)
    return result


def record_step_index_transition(
    rec: Mapping[str, Any],
    stats: KpiStatsLike,
    last_step_index: int | None,
) -> int | None:
    """Detect non-monotonic `step_index` transitions (`curr <= prev`) across transcript rows."""
    curr = rec.get("step_index")
    if isinstance(curr, bool) or not isinstance(curr, int):
        return last_step_index
    if last_step_index is not None and curr <= last_step_index:
        stats.step_index_inversions += 1
    return curr


def extract_plan_conv_ids(plan_path: Path | None) -> list[str]:
    """Extract optional `plan_conv_id` UUID(s) from `<leaf-stem>-plan.md` frontmatter."""
    if plan_path is None or not plan_path.is_file():
        return []
    fm, _ = parse_yaml_frontmatter(plan_path.read_text(encoding="utf-8"))
    raw = fm.get("plan_conv_id")
    if isinstance(raw, Sequence) and not isinstance(raw, str):
        return normalize_conv_ids([str(item) for item in raw])
    return normalize_conv_ids(str(raw) if raw is not None else None)


def resolve_report_conv_ids(
    raw_convs: Sequence[str] | None,
    *,
    plan_path: Path | None = None,
    env_conv_id: str | None = None,
) -> list[str]:
    """Resolve explicit `--conv`, plan `plan_conv_id`, or `$ANTIGRAVITY_CONVERSATION_ID`."""
    explicit_arg = bool(raw_convs)
    cli_convs = normalize_conv_ids(raw_convs)
    base_convs = cli_convs if explicit_arg else normalize_conv_ids(env_conv_id)
    plan_convs = extract_plan_conv_ids(plan_path)
    return normalize_conv_ids([*plan_convs, *base_convs])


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
