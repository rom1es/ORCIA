"""SQLite + `run_workflow` time-window discovery for spawned `self` worker conversations."""

from __future__ import annotations

import contextlib
import json
import re
import sqlite3
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.token_kpi import (
    extract_record_timestamp,
    normalize_conv_ids,
    parse_iso_timestamp,
)

_BG_TASK_ID_RE = re.compile(r"\btask id:\s*([0-9a-fA-F-]+/task-\d+)\b", re.IGNORECASE)
_MSG_SENDER_TASK_RE = re.compile(r"\bsender=([0-9a-fA-F-]+/task-\d+)(?=\s|$)")
_MSG_TASK_FINISHED_RE = re.compile(r'Task id "([0-9a-fA-F-]+/task-\d+)"', re.IGNORECASE)
_REQUIRED_COLUMNS = frozenset({"conversation_id", "project_id", "agent_name", "last_modified_time"})
DEFAULT_WINDOW_SLACK_BEFORE_S = 5.0
DEFAULT_WINDOW_SLACK_AFTER_S = 15.0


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


def _parse_valid_db_ts(raw: Any) -> datetime | None:
    if raw is None:
        return None
    dt = parse_iso_timestamp(str(raw))
    if dt is None or dt.year <= 1:
        return None
    return dt.astimezone(UTC)


def extract_run_workflow_windows(
    transcript_path: Path,
) -> tuple[list[tuple[datetime, datetime | None]], datetime | None]:
    """Extract `(start, end_or_none)` UTC windows for `run_workflow` calls in a transcript."""
    windows: list[list[datetime | None]] = []
    open_by_task: dict[str, int] = {}
    pending_no_task: int | None = None
    last_ts: datetime | None = None

    with transcript_path.open("r", encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            if not raw.strip():
                continue
            try:
                rec = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue

            ts = extract_record_timestamp(rec)
            if ts is not None:
                ts = ts.astimezone(UTC)
                last_ts = ts

            rec_type = rec.get("type")
            if rec_type == "PLANNER_RESPONSE":
                if (
                    pending_no_task is not None
                    and windows[pending_no_task][1] is None
                    and ts is not None
                ):
                    windows[pending_no_task][1] = ts
                pending_no_task = None
                tool_calls = rec.get("tool_calls") or []
                has_wf = any(
                    isinstance(tc, dict) and tc.get("name") == "run_workflow" for tc in tool_calls
                )
                if has_wf and ts is not None:
                    windows.append([ts, None])
                    pending_no_task = len(windows) - 1
            elif rec_type == "GENERIC" and pending_no_task is not None:
                match = _BG_TASK_ID_RE.search(str(rec.get("content") or ""))
                if match:
                    open_by_task[match.group(1)] = pending_no_task
                    pending_no_task = None
            elif rec_type == "SYSTEM_MESSAGE":
                content = str(rec.get("content") or "")
                matched_tids: list[str] = []
                for pattern in (_MSG_SENDER_TASK_RE, _MSG_TASK_FINISHED_RE):
                    m = pattern.search(content)
                    if m and m.group(1) not in matched_tids:
                        matched_tids.append(m.group(1))
                closed_any = False
                for tid in matched_tids:
                    idx = open_by_task.pop(tid, None)
                    if idx is not None:
                        closed_any = True
                        if ts is not None:
                            windows[idx][1] = ts
                if not closed_any and pending_no_task is not None and ts is not None:
                    windows[pending_no_task][1] = ts
                    pending_no_task = None

    result = [(w[0], w[1]) for w in windows if w[0] is not None]
    return result, last_ts


def _row_in_windows(
    lui: datetime | None,
    lmt: datetime | None,
    windows: Sequence[tuple[datetime, datetime]],
    *,
    slack_before_s: float,
    slack_after_s: float,
) -> bool:
    if lui is None and lmt is None:
        return False
    before = timedelta(seconds=slack_before_s)
    after = timedelta(seconds=slack_after_s)
    for w_start, w_end in windows:
        lo = w_start.astimezone(UTC) - before
        hi = w_end.astimezone(UTC) + after
        if lui is not None and lmt is not None:
            if lo <= lui <= hi and lo <= lmt <= hi:
                return True
        else:
            ts = lui if lui is not None else lmt
            if ts is not None and lo <= ts <= hi:
                return True
    return False


def discover_workflow_children(
    root_transcripts: Sequence[Path],
    *,
    db_path: Path | None,
    exclude_conv_ids: Sequence[str] | None = None,
    slack_before_s: float = DEFAULT_WINDOW_SLACK_BEFORE_S,
    slack_after_s: float = DEFAULT_WINDOW_SLACK_AFTER_S,
) -> list[str]:
    """Discover orphan `agent_name='self'` workflow children in the same `project_id`."""
    if db_path is None or not db_path.is_file() or not root_transcripts:
        return []

    active_roots: list[tuple[str, list[tuple[datetime, datetime | None]], datetime | None]] = []
    for path in root_transcripts:
        if not path.is_file():
            continue
        raw_windows, last_ts = extract_run_workflow_windows(path)
        if raw_windows:
            active_roots.append((_conv_id_from_path(path), raw_windows, last_ts))
    if not active_roots:
        return []

    excluded = set(normalize_conv_ids(exclude_conv_ids)) | {
        root_id for root_id, _, _ in active_roots
    }
    matched: dict[str, datetime] = {}
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    with contextlib.closing(sqlite3.connect(uri, uri=True)) as conn:
        try:
            cols = {
                str(row[1])
                for row in conn.execute("PRAGMA table_info(conversation_summaries)").fetchall()
            }
            if not _REQUIRED_COLUMNS.issubset(cols):
                return []
            has_parent_col = "parent_conversation_id" in cols
            has_lui_col = "last_user_input_time" in cols

            select_lui = "last_user_input_time" if has_lui_col else "NULL"
            where_parent = (
                " AND (parent_conversation_id IS NULL OR TRIM(parent_conversation_id) = '')"
                if has_parent_col
                else ""
            )
            query = (
                f"SELECT conversation_id, {select_lui}, last_modified_time "  # noqa: S608
                f"FROM conversation_summaries "
                f"WHERE project_id = ? AND agent_name = 'self'{where_parent}"
            )

            for root_id, raw_windows, last_ts in active_roots:
                root_row = conn.execute(
                    "SELECT project_id, last_modified_time FROM conversation_summaries "
                    "WHERE conversation_id = ?",
                    (root_id,),
                ).fetchone()
                if not root_row:
                    continue
                project_id = str(root_row[0] or "").strip()
                if not project_id:
                    continue
                db_lmt = _parse_valid_db_ts(root_row[1])
                closed_windows = [
                    (
                        w_start,
                        w_end
                        if w_end is not None
                        else max(
                            (t for t in (last_ts, db_lmt) if t is not None),
                            default=w_start,
                        ),
                    )
                    for w_start, w_end in raw_windows
                ]
                for cand_id, raw_lui, raw_lmt in conn.execute(query, (project_id,)).fetchall():
                    cid = str(cand_id or "").strip()
                    if not cid or cid in excluded:
                        continue
                    lui = _parse_valid_db_ts(raw_lui)
                    lmt = _parse_valid_db_ts(raw_lmt)
                    if not _row_in_windows(
                        lui,
                        lmt,
                        closed_windows,
                        slack_before_s=slack_before_s,
                        slack_after_s=slack_after_s,
                    ):
                        continue
                    sort_ts = lui if lui is not None else lmt
                    if sort_ts is not None and (cid not in matched or sort_ts < matched[cid]):
                        matched[cid] = sort_ts
        except sqlite3.Error:
            return []

    ordered = sorted(matched.items(), key=lambda item: (item[1], item[0]))
    return normalize_conv_ids([cid for cid, _ in ordered])
