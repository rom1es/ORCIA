"""Unit tests for `agent_token_report.py` `--output` safety and `model-catalog.toml` sync."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest
from scripts.agent_check_lib.model_catalog import (
    DEFAULT_MODEL_CATALOG_PATH,
    FALLBACK_MODEL_CATALOG,
    load_model_catalog_entries,
)
from scripts.agent_check_lib.token_kpi import parse_iso_timestamp
from scripts.agent_check_lib.token_parser import analyze_transcript
from scripts.agent_token_report import CostModelConfig, classify_model_tier
from scripts.agent_token_report import main as report_main
from scripts.tlr_generator_lib import load_optional_json


def _write_jsonl(path: Path, records: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


def _planner(
    model: str, fresh: int = 100, cached: int = 200, out: int = 25, send_to: tuple[str, ...] = ()
) -> dict[str, object]:
    rec: dict[str, object] = {
        "type": "PLANNER_RESPONSE",
        "model": model,
        "input_tokens": fresh,
        "cache_read_tokens": cached,
        "output_tokens": out,
    }
    if send_to:
        rec["tool_calls"] = [
            {"name": "send_message", "arguments": {"Recipient": r}} for r in send_to
        ]
    return rec


def _created(cid: str) -> dict[str, object]:
    msg = f'Created the following subagent: {{"conversationId": "{cid}"}}'
    return {"type": "GENERIC", "content": msg}


def _sys(ts: str, sender: str) -> dict[str, object]:
    return {"type": "SYSTEM_MESSAGE", "created_at": ts, "content": f"sender={sender}"}


def test_token_report_skip_writes_stderr_only_and_never_corrupts_output_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out_file = tmp_path / ".agent_check" / "token_report.json"

    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    rc_unset = report_main(["--format", "json", "--output", str(out_file)])
    assert rc_unset == 0
    cap_unset = capsys.readouterr()
    assert cap_unset.out == ""
    assert "SKIP: ORCIA_TRANSCRIPTS_DIR not set" in cap_unset.err
    missing_dir = tmp_path / "missing_transcripts"
    rc_missing = report_main(
        ["--transcripts-dir", str(missing_dir), "--format", "json", "--output", str(out_file)]
    )
    assert rc_missing == 0
    cap_missing = capsys.readouterr()
    assert cap_missing.out == ""
    assert f"SKIP: transcripts directory not found: {missing_dir}" in cap_missing.err
    assert not out_file.exists()
    assert load_optional_json(out_file) is None


def test_token_report_skip_deletes_stale_preexisting_output_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out_file = tmp_path / ".agent_check" / "token_report.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    stale_payload = json.dumps({"conversations_matched": 9, "total_input_tokens": 999999})

    out_file.write_text(stale_payload, encoding="utf-8")
    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    rc_unset = report_main(["--format", "json", "--output", str(out_file)])
    assert rc_unset == 0
    cap_unset = capsys.readouterr()
    assert cap_unset.out == ""
    assert "SKIP: ORCIA_TRANSCRIPTS_DIR not set" in cap_unset.err
    assert not out_file.exists()
    assert load_optional_json(out_file) is None

    out_file.write_text(stale_payload, encoding="utf-8")
    missing_dir = tmp_path / "missing_transcripts"
    rc_missing = report_main(
        ["--transcripts-dir", str(missing_dir), "--format", "json", "--output", str(out_file)]
    )
    assert rc_missing == 0
    cap_missing = capsys.readouterr()
    assert cap_missing.out == ""
    assert f"SKIP: transcripts directory not found: {missing_dir}" in cap_missing.err
    assert not out_file.exists()
    assert load_optional_json(out_file) is None


def test_token_report_output_writes_valid_json_when_transcripts_exist(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    _write_jsonl(
        tdir / "conv-1" / ".system_generated" / "logs" / "transcript.jsonl",
        [_planner("claude-opus-4-6", fresh=1000, cached=2000, out=100)],
    )
    out_file = tmp_path / ".agent_check" / "token_report.json"

    rc = report_main(
        [
            "--transcripts-dir",
            str(tdir),
            "--conv",
            "conv-1",
            "--format",
            "json",
            "--output",
            str(out_file),
        ]
    )
    assert rc == 0
    cap = capsys.readouterr()
    assert cap.out == ""
    assert out_file.is_file()

    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert payload["conversations_matched"] == 1
    assert payload["unrecognized_models"] == []
    assert payload["model_breakdown"]["claude-opus-4-6"]["tier"] == "standard"
    assert payload["weighted_cost_by_tier"]["standard"] == pytest.approx(2400.0)


def test_fallback_model_catalog_matches_bmad_model_catalog_toml_1_to_1() -> None:
    raw = tomllib.loads(DEFAULT_MODEL_CATALOG_PATH.read_text(encoding="utf-8"))
    catalog_pairs = tuple((str(m["id"]).strip(), str(m["tier"]).strip()) for m in raw["models"])
    assert catalog_pairs == FALLBACK_MODEL_CATALOG


def test_classify_model_tier_matches_every_entry_in_model_catalog(tmp_path: Path) -> None:
    raw = tomllib.loads(DEFAULT_MODEL_CATALOG_PATH.read_text(encoding="utf-8"))
    missing_entries = load_model_catalog_entries(tmp_path / "missing-catalog.toml")
    fallback_cfg = CostModelConfig(catalog_entries=missing_entries)
    live_cfg = CostModelConfig()

    for entry in raw["models"]:
        model_id = str(entry["id"])
        expected_tier = str(entry["tier"])
        provider = str(entry["provider"])
        for candidate in (model_id, f"{model_id}-202612", f"{provider}/{model_id}-high"):
            assert classify_model_tier(candidate, live_cfg) == expected_tier, candidate
            assert classify_model_tier(candidate, fallback_cfg) == expected_tier, candidate


@pytest.mark.parametrize(
    ("model_name", "expected_tier"),
    [
        ("gemini-4-neon-high", "standard"),
        ("gemini-4-hydrogen-high", "quick"),
        ("gemini-helium-high", "quick"),
        ("gemini-4-hydrogen-tiered-xhigh", "deep"),
        ("gemini-4-neon-xhigh", "deep"),
        ("gemini-4-hydrogen-tiered-high", "quick"),
        ("claude-opus-4-6", "standard"),
        ("claude-sonnet-4-6", "standard"),
        ("claude-fable-1", "deep"),
        ("gpt-astra-1", "deep"),
        ("gpt-sol-2", "standard"),
        ("kimi-pro-highspeed", "quick"),
        ("kimi-pro", "deep"),
        ("grok-non-reasoning", "quick"),
        ("grok-reasoning", "deep"),
        ("my-private-model-v1", "unknown"),
        ("my-private-model-xhigh", "unknown"),
        ("local/claude-opus-4-6", "unknown"),
        ("local/gemini-4-hydrogen-tiered-xhigh", "unknown"),
        ("unknown", "unknown"),
    ],
)
def test_classify_model_tier_variants_and_unknown_handling(
    model_name: str, expected_tier: str
) -> None:
    assert classify_model_tier(model_name) == expected_tier


def test_unrecognized_models_are_flagged_explicitly_in_json_and_markdown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    _write_jsonl(
        tdir / "conv-unknown" / "transcript.jsonl",
        [
            _planner("my-private-model-v1", fresh=100, cached=0, out=25),
            _planner("claude-fable-1", fresh=100, cached=0, out=25),
        ],
    )
    assert (
        report_main(["--transcripts-dir", str(tdir), "--conv", "conv-unknown", "--format", "json"])
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["unrecognized_models"] == ["my-private-model-v1"]
    assert data["model_breakdown"]["my-private-model-v1"]["tier"] == "unknown"
    assert data["weighted_cost_by_tier"]["unknown"] == pytest.approx(200.0)
    assert data["weighted_cost_by_tier"]["deep"] == pytest.approx(600.0)

    assert (
        report_main(
            ["--transcripts-dir", str(tdir), "--conv", "conv-unknown", "--format", "markdown"]
        )
        == 0
    )
    md = capsys.readouterr().out
    assert (
        "Unrecognized Models (`unknown` tier, `1.0x` default weight): `my-private-model-v1`" in md
    )
    assert "| `my-private-model-v1` | `unknown` |" in md


def test_xhigh_tiered_models_weight_deep_3x_vs_quick_1x_and_unknown_1x(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    xh, hi = "gemini-4-hydrogen-tiered-xhigh", "gemini-4-hydrogen-tiered-high"
    unk = "my-private-model-xhigh"
    rows = [_planner(xh, 100, 0, 25), _planner(hi, 100, 0, 25), _planner(unk, 100, 0, 25)]
    _write_jsonl(tdir / "conv-xhigh" / "transcript.jsonl", rows)
    assert (
        report_main(["--transcripts-dir", str(tdir), "--conv", "conv-xhigh", "--format", "json"])
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    mb, tiers = data["model_breakdown"], data["weighted_cost_by_tier"]
    assert (mb[xh]["tier"], mb[hi]["tier"], mb[unk]["tier"]) == ("deep", "quick", "unknown")
    assert tiers["deep"] == pytest.approx(600.0)
    assert tiers["quick"] == pytest.approx(200.0)
    assert tiers["unknown"] == pytest.approx(200.0)
    assert data["unrecognized_models"] == [unk]


def _planner_with_cmd(
    model: str, fresh: int, cached: int, tool: str, cmd: str, *, key: str = "CommandLine"
) -> dict[str, object]:
    return {
        "type": "PLANNER_RESPONSE",
        "model": model,
        "input_tokens": fresh,
        "cache_read_tokens": cached,
        "output_tokens": 50,
        "tool_calls": [{"name": tool, "arguments": {key: cmd}}],
    }


def test_kv_cache_cliff_and_shell_hygiene_telemetry_in_json_and_markdown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    m, p = "gemini-4-neon-high", _planner_with_cmd
    search_cmd = ".venv/bin/python scripts/agent_search.py pattern"
    _write_jsonl(
        tdir / "conv-hygiene" / "transcript.jsonl",
        [
            _planner(m, fresh=80_000, cached=0, out=100),  # Turn 1 cold start: not cliff
            _planner(m, fresh=50_000, cached=12_500, out=100),  # hit rate == 0.20: not cliff
            _planner(m, fresh=24_999, cached=0, out=100),  # fresh < 25k: not cliff
            _planner(m, fresh=43_393, cached=0, out=100),  # sub-50k cold handoff cliff
            p(m, 60_000, 5_000, "run_command", "pytest -q && ruff check"),  # cliff + &&
            p(m, 50_000, 0, "bash", "grep -rn foo scripts/"),  # cliff + raw grep
            p(m, 1_000, 5_000, "shell", "echo ok; rg bar app/"),
            p(m, 1_000, 5_000, "bash", "egrep -n pat x.py", key="command"),
            p(m, 1_000, 5_000, "bash", "fgrep -n pat x.py", key="command"),
            p(m, 1_000, 5_000, "run_command", "echo ok && grep foo bar"),
            p(m, 1_000, 5_000, "run_command", search_cmd),
            p(m, 1_000, 5_000, "run_command", "pytest -q | grep FAILED"),
        ],
    )

    assert (
        report_main(["--transcripts-dir", str(tdir), "--conv", "conv-hygiene", "--format", "json"])
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["kv_cache_cliff_count"] == 3
    assert data["shell_and_chain_count"] == 2
    assert data["raw_grep_or_rg_count"] == 5

    assert (
        report_main(
            ["--transcripts-dir", str(tdir), "--conv", "conv-hygiene", "--format", "markdown"]
        )
        == 0
    )
    md = capsys.readouterr().out
    assert "- Session Hygiene: KV-Cache cliffs `3`, `&&` chains `2`, raw `grep`/`rg` `5`" in md


def test_kpi_telemetry_peaks_edit_failures_and_reused_workers_in_json_and_markdown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    root_id = "11111111-1111-1111-1111-111111111111"
    reused_id = "22222222-2222-2222-2222-222222222222"
    fresh_id = "33333333-3333-3333-3333-333333333333"
    _write_jsonl(
        tdir / root_id / ".system_generated" / "logs" / "transcript_full.jsonl",
        [
            _planner("gemini-4-neon-high", fresh=10_000, cached=40_000, out=100),
            _created(reused_id),
            _created(fresh_id),
            _planner("gemini-4-neon-high", 20_000, 100_000, 100, send_to=(reused_id,)),
            _planner("gemini-4-neon-high", fresh=5_000, cached=60_000, out=50),
        ],
    )
    _write_jsonl(
        tdir / reused_id / ".system_generated" / "logs" / "transcript_full.jsonl",
        [
            _sys("2026-12-06T10:00:00Z", root_id),
            _planner("gemini-4-hydrogen-high", fresh=15_000, cached=70_000, out=80),
            {"type": "GENERIC", "status": "ERROR", "error": "no edits were applied"},
            {"type": "GENERIC", "status": "ERROR", "content": "target content not found"},
            {"type": "GENERIC", "status": "ERROR", "error": "command exited with code 1"},
            {"type": "GENERIC", "status": "DONE", "content": "target content not found"},
            _sys("2026-12-06T10:06:00Z", root_id),
            _planner("gemini-4-hydrogen-high", 5_000, 30_000, 40, send_to=(root_id, root_id)),
        ],
    )
    _write_jsonl(
        tdir / fresh_id / ".system_generated" / "logs" / "transcript_full.jsonl",
        [
            _sys("2026-12-06T10:00:00Z", root_id),
            _planner("gemini-4-hydrogen-high", fresh=5_000, cached=25_000, out=30),
            _sys("2026-12-06T10:20:00Z", f"{fresh_id}/task-1"),
            {"type": "USER_INPUT", "created_at": "2026-12-06T10:04:59Z", "content": "nudge"},
        ],
    )

    assert report_main(["--transcripts-dir", str(tdir), "--conv", root_id, "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["root_peak_context_tokens"] == 120_000
    assert data["max_subagent_peak_context_tokens"] == 85_000
    assert data["edit_file_failure_count"] == 2
    assert data["reused_worker_session_count"] == 1
    peaks = [
        (p["conv_id"], p["role"], p["peak_context_tokens"]) for p in data["per_conversation_peaks"]
    ]
    assert peaks == [
        (root_id, "root", 120_000),
        (reused_id, "subagent", 85_000),
        (fresh_id, "subagent", 30_000),
    ]

    md_argv = ["--transcripts-dir", str(tdir), "--conv", root_id, "--format", "markdown"]
    assert report_main(md_argv) == 0
    md = capsys.readouterr().out
    assert "- Session Hygiene: KV-Cache cliffs `0`, `&&` chains `0`, raw `grep`/`rg` `0`" in md
    assert "- Weighted Cost: " in md
    assert (
        "- Session KPIs: Root peak `120,000`, Max subagent peak `85,000`, "
        "`edit_file` failures `2`, reused worker sessions `1`"
    ) in md
    assert "#### Per-Conversation Peak Context" in md
    assert f"| `{reused_id}` | `subagent` | 2 | 85,000 | 2 |" in md


def test_kpi_reused_worker_gap_boundary_and_missing_timestamps(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert all(parse_iso_timestamp(v) is None for v in (None, "  ", "not-a-timestamp"))
    assert parse_iso_timestamp("2026-12-06T10:00:00") == parse_iso_timestamp("2026-12-06T10:00:00Z")

    tdir = tmp_path / "brain"
    root_id = "aaaa1111-1111-1111-1111-111111111111"
    sub_id = "bbbb2222-2222-2222-2222-222222222222"
    _write_jsonl(
        tdir / sub_id / "transcript.jsonl",
        [
            _sys("", root_id),
            {"type": "USER_INPUT", "created_at": "2026-12-06T10:00:00Z", "content": "start"},
            {"type": "USER_INPUT", "created_at": "2026-12-06T10:05:00Z", "content": "resume"},
            _planner("flash", fresh=1_000, cached=2_000, out=10),
        ],
    )
    assert report_main(["--transcripts-dir", str(tdir), "--conv", sub_id, "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["root_peak_context_tokens"] == 0
    assert data["max_subagent_peak_context_tokens"] == 3_000
    assert data["reused_worker_session_count"] == 1
    assert data["edit_file_failure_count"] == 0

    miss_argv = ["--transcripts-dir", str(tdir), "--conv", "missing", "--format", "json"]
    assert report_main(miss_argv) == 0
    empty = json.loads(capsys.readouterr().out)
    assert empty["root_peak_context_tokens"] == 0
    assert empty["max_subagent_peak_context_tokens"] == 0
    assert empty["per_conversation_peaks"] == []
    assert empty["edit_file_failure_count"] == 0
    assert empty["reused_worker_session_count"] == 0


def test_kpi_reused_worker_isolated_signals(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    r_a, s_a = "10000000-0000-0000-0000-000000000001", "20000000-0000-0000-0000-000000000002"
    _write_jsonl(
        tdir / r_a / "transcript.jsonl", [_created(s_a), _planner("flash", send_to=(s_a,))]
    )
    _write_jsonl(tdir / s_a / "transcript.jsonl", [_sys("2026-12-06T10:00:00Z", r_a)])
    st_a = analyze_transcript(tdir / s_a / "transcript.jsonl")
    assert (st_a.parent_message_turns, st_a.has_reused_turn_gap) == (1, False)
    assert report_main(["--transcripts-dir", str(tdir), "--conv", r_a, "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["reused_worker_session_count"] == 1

    r_b, s_b = "30000000-0000-0000-0000-000000000003", "40000000-0000-0000-0000-000000000004"
    _write_jsonl(
        tdir / s_b / "transcript.jsonl",
        [_sys("2026-12-06T10:00:00Z", r_b), _sys("2026-12-06T10:04:00Z", r_b)],
    )
    st_b = analyze_transcript(tdir / s_b / "transcript.jsonl")
    assert (st_b.parent_message_turns, st_b.has_reused_turn_gap) == (2, False)
    assert report_main(["--transcripts-dir", str(tdir), "--conv", s_b, "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["reused_worker_session_count"] == 1
