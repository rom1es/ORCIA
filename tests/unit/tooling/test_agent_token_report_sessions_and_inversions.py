"""Unit tests for multi-session `--conv` aggregation and `step_index` split-brain detection."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from scripts.agent_check_lib.token_kpi import (
    normalize_conv_ids,
    record_step_index_transition,
)
from scripts.agent_check_lib.token_parser import ConversationStats, analyze_transcript
from scripts.agent_token_report import main as report_main


def _write_jsonl(path: Path, records: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


def _planner(
    model: str = "gemini-4-neon-high",
    *,
    fresh: int = 100,
    cached: int = 200,
    out: int = 25,
    step_index: object = None,
    send_to: tuple[str, ...] = (),
) -> dict[str, object]:
    rec: dict[str, object] = {
        "type": "PLANNER_RESPONSE",
        "model": model,
        "input_tokens": fresh,
        "cache_read_tokens": cached,
        "output_tokens": out,
    }
    if step_index is not None:
        rec["step_index"] = step_index
    if send_to:
        rec["tool_calls"] = [
            {"name": "send_message", "arguments": {"Recipient": r}} for r in send_to
        ]
    return rec


def _sys(sender: str, *, step_index: object = 0) -> dict[str, object]:
    rec: dict[str, object] = {"type": "SYSTEM_MESSAGE", "content": f"sender={sender}"}
    if step_index is not None:
        rec["step_index"] = step_index
    return rec


@pytest.mark.parametrize(
    ("raw_convs", "expected"),
    [
        (None, []),
        ("", []),
        (" , , ", []),
        ("conv-a", ["conv-a"]),
        (" conv-a , conv-b , conv-a ", ["conv-a", "conv-b"]),
        (["conv-a,conv-b", "conv-b", " conv-c ", ""], ["conv-a", "conv-b", "conv-c"]),
    ],
)
def test_normalize_conv_ids_splits_strips_and_deduplicates(
    raw_convs: str | list[str] | None, expected: list[str]
) -> None:
    assert normalize_conv_ids(raw_convs) == expected


@pytest.mark.parametrize(
    "conv_args",
    [
        ["--conv", "{plan},{exec}"],
        ["--conv", "{plan}", "--conv", "{exec}"],
        ["--conv", " {plan} , {exec} ", "--conv", "{exec}"],
    ],
)
def test_token_report_aggregates_multi_conv_roots_and_deduplicates_shared_subagents(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], conv_args: list[str]
) -> None:
    tdir = tmp_path / "brain"
    plan_id = "aaaa1111-1111-1111-1111-111111111111"
    exec_id = "bbbb2222-2222-2222-2222-222222222222"
    sub_id = "cccc3333-3333-3333-3333-333333333333"
    unrelated_id = "dddd4444-4444-4444-4444-444444444444"

    _write_jsonl(
        tdir / plan_id / ".system_generated" / "logs" / "transcript_full.jsonl",
        [_planner(fresh=1000, cached=2000, out=100, step_index=0, send_to=(sub_id,))],
    )
    _write_jsonl(
        tdir / exec_id / ".system_generated" / "logs" / "transcript_full.jsonl",
        [_planner(fresh=3000, cached=4000, out=200, step_index=0, send_to=(sub_id,))],
    )
    _write_jsonl(
        tdir / sub_id / ".system_generated" / "logs" / "transcript_full.jsonl",
        [
            _sys(plan_id, step_index=0),
            _planner("flash", fresh=500, cached=500, out=50, step_index=1),
        ],
    )
    _write_jsonl(
        tdir / unrelated_id / ".system_generated" / "logs" / "transcript.jsonl",
        [_planner(fresh=99999, cached=0, out=999)],
    )

    resolved_args = [arg.format(plan=plan_id, exec=exec_id) for arg in conv_args]
    rc = report_main(["--transcripts-dir", str(tdir), *resolved_args, "--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["conversations_matched"] == 3
    assert data["root_conversations"] == 2
    assert data["subagent_conversations"] == 1
    assert sorted(data["matched_conv_ids"]) == sorted([plan_id, exec_id, sub_id])
    assert data["turns"] == 3
    assert data["fresh_input_tokens"] == 4500
    assert data["cached_input_tokens"] == 6500
    assert data["output_tokens"] == 350
    assert data["step_index_inversions"] == 0


def test_token_report_single_conv_and_missing_dir_skip_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    root_id = "11111111-1111-1111-1111-111111111111"
    other_id = "22222222-2222-2222-2222-222222222222"
    _write_jsonl(tdir / root_id / "transcript.jsonl", [_planner(fresh=400, cached=600, out=40)])
    _write_jsonl(tdir / other_id / "transcript.jsonl", [_planner(fresh=900, cached=100, out=90)])

    assert report_main(["--transcripts-dir", str(tdir), "--conv", root_id, "--format", "json"]) == 0
    single = json.loads(capsys.readouterr().out)
    assert single["conversations_matched"] == 1
    assert single["matched_conv_ids"] == [root_id]
    assert single["fresh_input_tokens"] == 400

    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "empty-home")
    assert report_main(["--conv", f"{root_id},{other_id}"]) == 0
    cap = capsys.readouterr()
    assert cap.out == ""
    assert "SKIP: ORCIA_TRANSCRIPTS_DIR not set" in cap.err


def test_record_step_index_transition_ignores_bool_and_missing_values() -> None:
    stats = ConversationStats(conv_id="conv-unit")
    last: int | None = None
    for row in (
        {"type": "SYSTEM_MESSAGE", "step_index": 0},
        {"type": "GENERIC"},
        {"type": "GENERIC", "step_index": True},
        {"type": "GENERIC", "step_index": False},
        {"type": "GENERIC", "step_index": "1"},
        {"type": "PLANNER_RESPONSE", "step_index": 2},
        {"type": "PLANNER_RESPONSE", "step_index": 1},
        {"type": "PLANNER_RESPONSE", "step_index": 1},
    ):
        last = record_step_index_transition(row, stats, last)
    assert stats.step_index_inversions == 2
    assert last == 1


@pytest.mark.parametrize(
    ("step_sequence", "expected_inversions"),
    [
        ([0, 2, 1], 1),
        ([0, 1, 1], 1),
        ([0, 1, 2], 0),
        ([0, True, False, None, 1, 2], 0),
    ],
)
def test_token_report_step_index_inversions_in_json_and_markdown(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    step_sequence: list[object],
    expected_inversions: int,
) -> None:
    tdir = tmp_path / "brain"
    conv_id = "aaaa5555-5555-5555-5555-555555555555"
    rows: list[dict[str, object]] = [{"type": "SYSTEM_MESSAGE", "content": "init"}]
    for idx, step in enumerate(step_sequence):
        if idx == 0:
            rec: dict[str, object] = {"type": "USER_INPUT", "content": "go"}
            if step is not None:
                rec["step_index"] = step
            rows.append(rec)
        else:
            rows.append(_planner(fresh=100, cached=200, out=25, step_index=step))
    _write_jsonl(tdir / conv_id / "transcript.jsonl", rows)

    stats = analyze_transcript(tdir / conv_id / "transcript.jsonl")
    assert stats.step_index_inversions == expected_inversions

    assert report_main(["--transcripts-dir", str(tdir), "--conv", conv_id, "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["step_index_inversions"] == expected_inversions
    assert payload["per_conversation_peaks"][0]["step_index_inversions"] == expected_inversions

    assert (
        report_main(["--transcripts-dir", str(tdir), "--conv", conv_id, "--format", "markdown"])
        == 0
    )
    md = capsys.readouterr().out
    assert "- Session Hygiene: KV-Cache cliffs `0`, `&&` chains `0`, raw `grep`/`rg` `0`" in md
    assert "- Session KPIs: Root peak " in md
    if expected_inversions > 0:
        assert "> WARNING:" in md
        assert "step_index_inversions" in md
        assert f"`{expected_inversions}`" in md
    else:
        assert "> WARNING:" not in md


def test_token_report_sums_step_index_inversions_across_multiple_sessions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    c1 = "1111aaaa-1111-1111-1111-111111111111"
    c2 = "2222bbbb-2222-2222-2222-222222222222"
    _write_jsonl(
        tdir / c1 / "transcript.jsonl",
        [_planner(fresh=200, step_index=0), _planner(fresh=300, step_index=0)],
    )
    _write_jsonl(
        tdir / c2 / "transcript.jsonl",
        [
            _planner(fresh=100, step_index=0),
            {"type": "GENERIC", "step_index": 3},
            _planner(fresh=100, step_index=2),
            _planner(fresh=100, step_index=2),
        ],
    )
    assert (
        report_main(["--transcripts-dir", str(tdir), "--conv", f"{c1},{c2}", "--format", "json"])
        == 0
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["step_index_inversions"] == 3
    per_conv = {p["conv_id"]: p["step_index_inversions"] for p in payload["per_conversation_peaks"]}
    assert per_conv == {c1: 1, c2: 2}


def test_token_report_empty_or_comma_only_conv_fails_closed_and_missing_conv_strict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    tdir = tmp_path / "brain"
    _write_jsonl(
        tdir / "conv-existing" / "transcript.jsonl",
        [_planner(fresh=500, cached=500, out=50)],
    )
    assert report_main(["--transcripts-dir", str(tdir), "--conv", " , ", "--format", "json"]) == 2
    assert "brain-wide --story sweeps are forbidden" in capsys.readouterr().err

    assert (
        report_main(["--transcripts-dir", str(tdir), "--conv", "missing-id", "--format", "json"])
        == 0
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["conversations_matched"] == 0
    assert payload["matched_conv_ids"] == []

    rc_strict = report_main(
        ["--transcripts-dir", str(tdir), "--conv", "missing-id", "--strict", "--format", "markdown"]
    )
    assert rc_strict == 1
    assert "> WARNING: 0 transcript files matched" in capsys.readouterr().out
