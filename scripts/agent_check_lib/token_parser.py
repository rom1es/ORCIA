"""JSONL transcript discovery and parsing for dev-only `scripts/agent_token_report.py` (`T-D9`)."""

from __future__ import annotations

import ast
import json
import re
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.token_discovery import (  # noqa: E402
    _conv_id_from_path as _conv_id_from_path,
)
from scripts.agent_check_lib.token_discovery import (  # noqa: E402
    discover_transcript_files as discover_transcript_files,
)
from scripts.agent_check_lib.token_discovery import (  # noqa: E402
    resolve_project_conv_ids as resolve_project_conv_ids,
)
from scripts.agent_check_lib.token_discovery import (  # noqa: E402
    resolve_target_transcripts as resolve_target_transcripts,
)
from scripts.agent_check_lib.token_discovery import (  # noqa: E402
    resolve_transcripts_dir as resolve_transcripts_dir,
)
from scripts.agent_check_lib.token_kpi import (
    PARENT_SENDER_RE as PARENT_SENDER_RE,
)
from scripts.agent_check_lib.token_kpi import (
    READ_TOOLS as READ_TOOLS,
)
from scripts.agent_check_lib.token_kpi import (
    WRITE_TOOLS as WRITE_TOOLS,
)
from scripts.agent_check_lib.token_kpi import (  # noqa: E402
    coerce_line_int,
    extract_parent_from_text,
    extract_record_timestamp,
    extract_send_message_recipient,
    first_val,
    is_docs_path,
    is_test_path,
    record_non_llm_kpi_signals,
    record_step_index_transition,
    unwrap_json_str,
)

TEST_CMD_RE = re.compile(
    r"\b(?:agent_check\.py\s+(?:static|impact|full|all|fuzz|budget|gate|e2e-shards|fmt-check|fmt-fix)|"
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
KV_CLIFF_FRESH_MIN = 25_000
KV_CLIFF_MAX_HIT_RATE = 0.20
KV_IDLE_TTL_GAP_SECONDS = 300.0
ASYNC_TASK_WAKEUP_SENDER_RE = re.compile(r"\bsender=[^\s/]+/task-[^\s\]>\"']+", re.IGNORECASE)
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
    async_task_wakeup_cliff_count: int = 0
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
    model_cliff_fresh_input_tokens: dict[str, int] = field(default_factory=lambda: defaultdict(int))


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


def is_async_task_wakeup_message(rec: Mapping[str, Any]) -> bool:
    """Return True for `SYSTEM_MESSAGE` rows with async `sender=<conv>/task-*` wakeups."""
    if rec.get("type") != "SYSTEM_MESSAGE":
        return False
    return ASYNC_TASK_WAKEUP_SENDER_RE.search(str(rec.get("content") or "")) is not None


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
    last_llm_ts: datetime | None = None
    prev_model: str | None = None
    last_exit_plan_turn: int | None = None
    saw_async_task_wakeup = False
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
        if rec.get("type") == "USER_INPUT":
            saw_async_task_wakeup = False
        elif is_async_task_wakeup_message(rec):
            saw_async_task_wakeup = True
        if not _is_llm_turn_record(rec):
            continue
        stats.turns += 1
        fresh, cached, output = extract_tokens(rec)
        model = str(first_val(rec, "model", "model_name", "modelVersion") or "unknown").strip()
        ts = extract_record_timestamp(rec)
        llm_gap_s = (
            (ts - last_llm_ts).total_seconds()
            if (ts is not None and last_llm_ts is not None)
            else None
        )
        if ts is not None:
            last_llm_ts = ts
        stats.peak_context_tokens = max(stats.peak_context_tokens, fresh + cached)
        if (
            stats.turns > 1
            and fresh >= KV_CLIFF_FRESH_MIN
            and cached / (fresh + cached) < KV_CLIFF_MAX_HIT_RATE
        ):
            stats.kv_cache_cliff_count += 1
            stats.model_cliff_fresh_input_tokens[model] += fresh
            since_epm = (
                (stats.turns - last_exit_plan_turn) if last_exit_plan_turn is not None else None
            )
            if (
                saw_async_task_wakeup
                and (prev_model is None or prev_model == model)
                and (since_epm is None or since_epm > 2)
                and (llm_gap_s is None or llm_gap_s < KV_IDLE_TTL_GAP_SECONDS)
            ):
                stats.async_task_wakeup_cliff_count += 1
        stats.fresh_input_tokens += fresh
        stats.cached_input_tokens += cached
        stats.output_tokens += output
        stats.model_turns[model] += 1
        stats.model_fresh_input_tokens[model] += fresh
        stats.model_cached_input_tokens[model] += cached
        stats.model_output_tokens[model] += output
        turn_acts: set[str] = set()
        turn_saw_exit = False
        for name, args in extract_tool_calls(rec):
            turn_acts.add(_classify_call(name, args))
            recipient = extract_send_message_recipient(
                name, args, own_conv_id=cid, parent_conv_id=stats.parent_conv_id
            )
            if recipient:
                stats.subagent_invocations[recipient] += 1
            low_name = name.lower()
            if low_name == "exit_plan_mode":
                turn_saw_exit = True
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
        if turn_saw_exit:
            last_exit_plan_turn = stats.turns
        prev_model = model
        saw_async_task_wakeup = False
    return stats
