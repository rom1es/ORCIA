"""JSONL transcript discovery and parsing for dev-only `scripts/agent_token_report.py` (`T-D9`)."""

from __future__ import annotations

import ast
import json
import re
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.token_kpi import (
    PARENT_SENDER_RE as PARENT_SENDER_RE,
)
from scripts.agent_check_lib.token_kpi import (
    READ_TOOLS as READ_TOOLS,
)
from scripts.agent_check_lib.token_kpi import (
    WRITE_TOOLS as WRITE_TOOLS,
)
from scripts.agent_check_lib.token_kpi import (
    coerce_line_int,
    extract_parent_from_text,
    extract_send_message_recipient,
    first_val,
    is_docs_path,
    is_test_path,
    normalize_conv_ids,
    record_non_llm_kpi_signals,
    record_step_index_transition,
    unwrap_json_str,
)

TEST_CMD_RE = re.compile(
    r"\b(?:agent_check\.py\s+(?:static|impact|full|all|fuzz|budget|gate|e2e-shards)|"
    r"pytest|vitest|ruff|mypy|lint-imports|playwright|turbo|"
    r"site:check|coverage|lint_spine\.py|lint_tests\.py|mutmut|"
    r"check_agent_rules\.py|lint_agent_governance\.py|check_implementation_docs\.py|"
    r"generate_test_fixture_index\.py|export_openapi\.py|generate_vitest_openapi_mocks\.py)\b"
)
GEN_PATH_RE = re.compile(r"(?:^|/)(?:generated/|openapi\.json$|pnpm-lock\.yaml$|uv\.lock$)")
R_READ_02_PATH_RE = re.compile(
    r"(?:^|/)(?:generated/|archive-v6/|bmad/archive/|(?:apps/web|packages/[^/]+)/dist/|"
    r"openapi\.json$|pnpm-lock\.yaml$|uv\.lock$|"
    r"architecture\.md$|docs/testing-strategy\.md$|"
    r"tech-lead-reports/README\.md$|"
    r"capabilities\.yaml$)"
)
KV_CLIFF_FRESH_MIN = 50_000
KV_CLIFF_MAX_HIT_RATE = 0.20
SHELL_AND_CHAIN_RE = re.compile(r"\s&&\s")
RAW_GREP_RG_RE = re.compile(r"(?:^|[;&]\s*)(?:(?:e|f)?grep\b|rg\b)")
ACT_ORDER = (
    "run_test_or_check",
    "poll_task",
    "write_test",
    "read_test",
    "write_src",
    "read_src",
    "write_docs",
    "read_docs",
    "shell_explore",
    "code_intel",
    "manage_task",
    "other_tool",
)
TEST_ACTIVITIES = frozenset({"run_test_or_check", "write_test", "read_test"})


@dataclass(slots=True)
class ConversationStats:
    """Aggregated token, model, and activity metrics for one conversation transcript."""

    conv_id: str
    parent_conv_id: str | None = None
    turns: int = 0
    fresh_input_tokens: int = 0
    cached_input_tokens: int = 0
    output_tokens: int = 0
    total_read_file_calls: int = 0
    duplicate_read_file_calls: int = 0
    post_edit_reread_count: int = 0
    generated_full_read_count: int = 0
    r_read_02_full_read_count: int = 0
    read_paths: set[str] = field(default_factory=set)
    kv_cache_cliff_count: int = 0
    shell_and_chain_count: int = 0
    raw_grep_or_rg_count: int = 0
    peak_context_tokens: int = 0
    edit_file_failure_count: int = 0
    parent_message_turns: int = 0
    has_reused_turn_gap: bool = False
    step_index_inversions: int = 0
    subagent_invocations: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    activity_turns: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    activity_input_tokens: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    model_turns: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    model_fresh_input_tokens: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    model_cached_input_tokens: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    model_output_tokens: dict[str, int] = field(default_factory=lambda: defaultdict(int))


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


def extract_tokens(record: dict[str, Any]) -> tuple[int, int, int]:
    """Return `(fresh_input, cached_input, output)` aligned with the Epic 30-31 baseline formula."""
    u = first_val(record, "usage", "token_usage", "usageMetadata") or record
    if not isinstance(u, dict):
        return 0, 0, 0
    out = int(first_val(u, "output_tokens", "completion_tokens", "candidatesTokenCount") or 0)
    if "cache_read_tokens" in u:
        return int(u.get("input_tokens") or 0), int(u.get("cache_read_tokens") or 0), out
    if "cache_read_input_tokens" in u:
        return int(u.get("input_tokens") or 0), int(u.get("cache_read_input_tokens") or 0), out
    if "fresh_input_tokens" in u:
        return int(u.get("fresh_input_tokens") or 0), int(u.get("cached_input_tokens") or 0), out
    total_in = int(first_val(u, "prompt_tokens", "input_tokens", "promptTokenCount") or 0)
    details = first_val(u, "prompt_tokens_details", "input_tokens_details")
    cached_sub = details.get("cached_tokens") if isinstance(details, dict) else 0
    cached = int(cached_sub or first_val(u, "cached_input_tokens", "cachedContentTokenCount") or 0)
    return max(0, total_in - cached), cached, out


def _parse_calls_field(raw_calls: Any) -> list[Any]:
    if isinstance(raw_calls, list):
        return raw_calls
    if isinstance(raw_calls, str) and raw_calls.strip():
        try:
            parsed = json.loads(raw_calls)
            return parsed if isinstance(parsed, list) else []
        except json.JSONDecodeError:
            try:
                parsed = ast.literal_eval(raw_calls)
                return parsed if isinstance(parsed, list) else []
            except (ValueError, SyntaxError):
                return []
    return []


def extract_tool_calls(record: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Extract `(tool_name, args_dict)` pairs from list or serialized `tool_calls` fields."""
    calls: list[tuple[str, dict[str, Any]]] = []
    items = _parse_calls_field(first_val(record, "tool_calls", "calls", "tool_uses"))
    if not items and record.get("tool_name"):
        items = [{"name": record["tool_name"], "arguments": first_val(record, "arguments", "args")}]
    for item in items:
        if not isinstance(item, dict):
            continue
        name = str(first_val(item, "name", "tool_name") or "").strip()
        raw_args = first_val(item, "arguments", "args", "input")
        if isinstance(raw_args, str):
            try:
                raw_args = json.loads(raw_args)
            except json.JSONDecodeError:
                raw_args = {}
        if name:
            calls.append((name, raw_args if isinstance(raw_args, dict) else {}))
    return calls


def _read_path_and_range(args: dict[str, Any]) -> tuple[str, int | None, int | None]:
    path_val = unwrap_json_str(first_val(args, "Path", "path", "file_path", "TargetFile"))
    start = coerce_line_int(first_val(args, "StartLine", "start_line"))
    end = coerce_line_int(first_val(args, "EndLine", "end_line"))
    return path_val, start, end


def _is_dup_read(
    seen: dict[str, list[tuple[int | None, int | None]]],
    path_val: str,
    start: int | None,
    end: int | None,
) -> bool:
    prev = seen.get(path_val, [])
    if not prev:
        return False
    if start is None and end is None:
        return True
    s1, e1 = start or 1, end or 10**9
    return any(
        (ps is None and pe is None) or (s1 <= (pe or 10**9) and (ps or 1) <= e1) for ps, pe in prev
    )


def _classify_call(name: str, args: dict[str, Any]) -> str:
    low = name.lower()
    if low in READ_TOOLS or low in WRITE_TOOLS:
        path_val, _, _ = _read_path_and_range(args)
        prefix = "read" if low in READ_TOOLS else "write"
        if is_test_path(path_val):
            return f"{prefix}_test"
        return f"{prefix}_docs" if is_docs_path(path_val) else f"{prefix}_src"
    if low in {"run_command", "bash", "shell"}:
        cmd = str(first_val(args, "CommandLine", "command") or "")
        return "run_test_or_check" if TEST_CMD_RE.search(cmd) else "shell_explore"
    if low == "manage_task":
        act = str(first_val(args, "Action", "action") or "").lower()
        return "poll_task" if act in {"status", "list", ""} else "manage_task"
    return "code_intel" if ("gitnexus" in low or low == "call_mcp_tool") else "other_tool"


def _is_llm_turn_record(rec: dict[str, Any]) -> bool:
    """In Antigravity transcripts only `PLANNER_RESPONSE` rows represent billed LLM turns."""
    rec_type = rec.get("type")
    return rec_type == "PLANNER_RESPONSE" if isinstance(rec_type, str) else True


def analyze_transcript(jsonl_path: Path) -> ConversationStats:
    """Parse one JSONL transcript into token, model, activity, and read-discipline counters."""
    cid = _conv_id_from_path(jsonl_path)
    stats = ConversationStats(conv_id=cid)
    seen: dict[str, list[tuple[int | None, int | None]]] = defaultdict(list)
    mutated_paths: set[str] = set()
    last_turn_ts: datetime | None = None
    last_step_index: int | None = None

    for line_idx, raw in enumerate(jsonl_path.read_text("utf-8", "replace").splitlines()):
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(rec, dict):
            continue
        if (
            stats.parent_conv_id is None
            and rec.get("type") == "SYSTEM_MESSAGE"
            and rec.get("step_index", line_idx) == 0
        ):
            stats.parent_conv_id = extract_parent_from_text(str(rec.get("content") or ""), cid)
        last_turn_ts = record_non_llm_kpi_signals(rec, stats, last_turn_ts)
        last_step_index = record_step_index_transition(rec, stats, last_step_index)
        if not _is_llm_turn_record(rec):
            continue
        stats.turns += 1
        fresh, cached, output = extract_tokens(rec)
        stats.peak_context_tokens = max(stats.peak_context_tokens, fresh + cached)
        if (
            stats.turns > 1
            and fresh >= KV_CLIFF_FRESH_MIN
            and cached / (fresh + cached) < KV_CLIFF_MAX_HIT_RATE
        ):
            stats.kv_cache_cliff_count += 1
        stats.fresh_input_tokens += fresh
        stats.cached_input_tokens += cached
        stats.output_tokens += output
        model = str(first_val(rec, "model", "model_name", "modelVersion") or "unknown").strip()
        stats.model_turns[model] += 1
        stats.model_fresh_input_tokens[model] += fresh
        stats.model_cached_input_tokens[model] += cached
        stats.model_output_tokens[model] += output
        turn_acts: set[str] = set()
        for name, args in extract_tool_calls(rec):
            turn_acts.add(_classify_call(name, args))
            recipient = extract_send_message_recipient(
                name, args, own_conv_id=cid, parent_conv_id=stats.parent_conv_id
            )
            if recipient:
                stats.subagent_invocations[recipient] += 1
            low_name = name.lower()
            if low_name in {"run_command", "bash", "shell"}:
                cmd = str(first_val(args, "CommandLine", "command") or "")
                if SHELL_AND_CHAIN_RE.search(cmd):
                    stats.shell_and_chain_count += 1
                if RAW_GREP_RG_RE.search(cmd):
                    stats.raw_grep_or_rg_count += 1
            if low_name in WRITE_TOOLS:
                wp, _, _ = _read_path_and_range(args)
                if wp:
                    norm_wp = wp.replace("\\", "/")
                    seen.pop(norm_wp, None)
                    mutated_paths.add(norm_wp)
            if low_name in READ_TOOLS:
                p, s, e = _read_path_and_range(args)
                if p:
                    norm_p = p.replace("\\", "/")
                    stats.total_read_file_calls += 1
                    stats.read_paths.add(norm_p)
                    if _is_dup_read(seen, norm_p, s, e):
                        stats.duplicate_read_file_calls += 1
                    elif norm_p in mutated_paths:
                        stats.post_edit_reread_count += 1
                    seen[norm_p].append((s, e))
                    is_full = s is None and e is None
                    if is_full and GEN_PATH_RE.search(norm_p):
                        stats.generated_full_read_count += 1
                    if is_full and R_READ_02_PATH_RE.search(norm_p):
                        stats.r_read_02_full_read_count += 1
        primary = next((a for a in ACT_ORDER if a in turn_acts), "no_tool_turn")
        stats.activity_turns[primary] += 1
        stats.activity_input_tokens[primary] += fresh + cached
    return stats


def _canonical_transcripts(tdir: Path) -> list[Path]:
    by_parent: dict[Path, dict[str, Path]] = defaultdict(dict)
    for cand in sorted(tdir.rglob("*.jsonl")):
        if "chunks" not in cand.parts:
            by_parent[cand.parent][cand.name] = cand
    selected: list[Path] = []
    for parent in sorted(by_parent):
        names = by_parent[parent]
        pick = names.get("transcript_full.jsonl") or names.get("transcript.jsonl")
        selected.extend([pick] if pick else names.values())
    return selected


def _matches(path: Path, *, story: str | None, convs: list[str]) -> bool:
    posix = path.as_posix()
    if convs and not any(c in posix for c in convs):
        return False
    if not story:
        return True
    low = story.lower()
    norm_story = low.replace(".", "-")
    posix_low = posix.lower()
    if low in posix_low or norm_story in posix_low.replace(".", "-"):
        return True
    head_low = "\n".join(_read_head_lines(path, max_lines=50)).lower()
    return low in head_low or norm_story in head_low.replace(".", "-")


def discover_transcript_files(
    tdir: Path,
    *,
    story: str | None = None,
    convs: Sequence[str] | None = None,
    include_subagents: bool = True,
) -> list[Path]:
    """Locate canonical transcript JSONLs, optionally expanding spawned subagent transcripts."""
    if not tdir.is_dir():
        return []
    conv_filters = normalize_conv_ids(convs)
    canonical = _canonical_transcripts(tdir)
    matched = [p for p in canonical if _matches(p, story=story, convs=conv_filters)]
    if not include_subagents or (not conv_filters and not story):
        return matched

    parent_map = {p: _extract_parent_from_head(p) for p in canonical}
    known_ids = set(conv_filters) | {_conv_id_from_path(p) for p in matched}
    matched_set = set(matched)
    changed = True
    while changed:
        changed = False
        for cand in canonical:
            if cand in matched_set:
                continue
            parent_id = parent_map.get(cand)
            if parent_id and any(k == parent_id or k in parent_id for k in known_ids):
                matched_set.add(cand)
                known_ids.add(_conv_id_from_path(cand))
                changed = True
    return [p for p in canonical if p in matched_set]
