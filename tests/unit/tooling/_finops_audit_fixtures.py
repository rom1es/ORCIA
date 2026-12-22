"""Shared synthetic fixture builders for `test_agent_finops_audit.py`."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return path


def make_workflow_summaries_db(
    db_path: Path,
    rows: list[tuple[str, str, str, str, int, str, str, str | None, str]],
) -> Path:
    """Create full schema with `agent_name`, `parent_conversation_id`, `last_user_input_time`."""
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE conversation_summaries ("
        "conversation_id TEXT PRIMARY KEY, title TEXT, project_id TEXT, "
        "workspace_uris TEXT, step_count INTEGER, last_modified_time TEXT, "
        "agent_name TEXT, parent_conversation_id TEXT, last_user_input_time TEXT)"
    )
    conn.executemany(
        "INSERT INTO conversation_summaries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()
    return db_path


def minimal_turn(step: int, ts: str, model: str = "gemini-helium-high") -> dict[str, Any]:
    return {
        "step_index": step,
        "type": "PLANNER_RESPONSE",
        "created_at": ts,
        "model": model,
        "input_tokens": 1_000,
        "cache_read_tokens": 500,
        "output_tokens": 100,
    }


def workflow_root_records(root_id: str) -> list[dict[str, Any]]:
    return [
        {"step_index": 0, "type": "USER_INPUT", "created_at": "2026-12-22T10:24:14Z"},
        {
            "step_index": 1,
            "type": "PLANNER_RESPONSE",
            "created_at": "2026-12-22T10:26:31Z",
            "model": "gemini-4-neon-high",
            "input_tokens": 2_000,
            "cache_read_tokens": 0,
            "output_tokens": 200,
            "tool_calls": [
                {"name": "update_focus", "arguments": {"focus": "Running epic"}},
                {"name": "run_workflow", "arguments": {"Script": "..."}},
            ],
        },
        {"step_index": 2, "type": "GENERIC", "created_at": "2026-12-22T10:26:40Z", "content": "OK"},
        {
            "step_index": 3,
            "type": "GENERIC",
            "created_at": "2026-12-22T10:26:41Z",
            "content": f"Tool is running as a background task with task id: {root_id}/task-3",
        },
        {
            "step_index": 4,
            "type": "SYSTEM_MESSAGE",
            "created_at": "2026-12-22T13:33:13Z",
            "content": (
                f"[Message] sender={root_id}/task-3 "
                f'content=Task id "{root_id}/task-3" finished with result: ok'
            ),
        },
        minimal_turn(5, "2026-12-22T13:33:16Z", "gemini-4-neon-high"),
    ]


def setup_workflow_fixture(tmp_path: Path) -> dict[str, Any]:
    """Build synthetic brain dir + full SQLite DB for `run_workflow` child discovery tests."""
    tdir = tmp_path / "brain"
    root_id = "e7d74123-0000-0000-0000-000000000001"
    self_1 = "11111111-0000-0000-0000-000000000001"
    self_2_boundary = "22222222-0000-0000-0000-000000000002"
    research_1 = "33333333-0000-0000-0000-000000000003"
    self_out_window = "44444444-0000-0000-0000-000000000004"
    self_other_proj = "55555555-0000-0000-0000-000000000005"
    self_has_parent = "66666666-0000-0000-0000-000000000006"
    self_active = "77777777-0000-0000-0000-000000000007"
    research_active = "88888888-0000-0000-0000-000000000008"
    non_self_row = "99999999-0000-0000-0000-000000000009"

    def logs(cid: str) -> Path:
        return tdir / cid / ".system_generated" / "logs" / "transcript_full.jsonl"

    write_jsonl(logs(root_id), workflow_root_records(root_id))
    for cid in (
        self_1,
        self_2_boundary,
        self_out_window,
        self_other_proj,
        self_has_parent,
        self_active,
        non_self_row,
    ):
        write_jsonl(logs(cid), [minimal_turn(0, "2026-12-22T11:00:00Z")])
    for sub_id, parent_id, sub_ts in (
        (research_1, self_1, "2026-12-22T11:05:00Z"),
        (research_active, self_active, "2026-12-22T12:05:00Z"),
    ):
        write_jsonl(
            logs(sub_id),
            [
                {"step_index": 0, "type": "SYSTEM_MESSAGE", "content": f"sender={parent_id}"},
                minimal_turn(1, sub_ts),
            ],
        )

    uri_wt = "file:///repo/wt"
    zero_ts = "0001-01-01 00:00:00+00:00"
    rows: list[tuple[str, str, str, str, int, str, str, str | None, str]] = [
        (
            root_id,
            "Epic 2 Root",
            "proj-wf",
            uri_wt,
            50,
            "2026-12-22 13:33:22.561859502+00:00",
            "",
            "",
            "2026-12-22 10:24:14.411192246+00:00",
        ),
        (
            self_1,
            "",
            "proj-wf",
            uri_wt,
            120,
            "2026-12-22 11:34:42.794428000+00:00",
            "self",
            "",
            "2026-12-22 10:26:54.197326000+00:00",
        ),
        (
            self_2_boundary,
            "",
            "proj-wf",
            uri_wt,
            12,
            "2026-12-22 13:33:13.034244999+00:00",
            "self",
            None,
            "2026-12-22 13:32:14.990197000+00:00",
        ),
        (
            research_1,
            "",
            "proj-wf",
            uri_wt,
            38,
            "2026-12-22 11:05:00.000000000+00:00",
            "research",
            self_1,
            zero_ts,
        ),
        (
            self_out_window,
            "",
            "proj-wf",
            uri_wt,
            90,
            "2026-12-20 23:08:27.262540000+00:00",
            "self",
            "",
            "2026-12-20 22:45:33.868277000+00:00",
        ),
        (
            self_other_proj,
            "",
            "proj-other",
            "file:///repo/other",
            40,
            "2026-12-22 11:30:00.000000000+00:00",
            "self",
            "",
            "2026-12-22 11:00:00.000000000+00:00",
        ),
        (
            self_has_parent,
            "",
            "proj-wf",
            uri_wt,
            40,
            "2026-12-22 11:30:00.000000000+00:00",
            "self",
            "other-parent",
            "2026-12-22 11:00:00.000000000+00:00",
        ),
        (
            self_active,
            "",
            "proj-wf",
            uri_wt,
            40,
            "2026-12-22 12:10:00.000000000+00:00",
            "self",
            "",
            "2026-12-22 12:00:00.000000000+00:00",
        ),
        (
            research_active,
            "",
            "proj-wf",
            uri_wt,
            20,
            "2026-12-22 12:05:00.000000000+00:00",
            "research",
            self_active,
            zero_ts,
        ),
        (
            non_self_row,
            "Unrelated chat",
            "proj-wf",
            uri_wt,
            15,
            "2026-12-22 11:30:00.000000000+00:00",
            "",
            "",
            "2026-12-22 11:00:00.000000000+00:00",
        ),
    ]
    db = make_workflow_summaries_db(tmp_path / "conversation_summaries.db", rows)
    return {
        "tdir": tdir,
        "db": db,
        "root_id": root_id,
        "self_1": self_1,
        "self_2": self_2_boundary,
        "research_1": research_1,
        "self_active": self_active,
    }
