"""Unit tests for dev-only `scripts/agent_token_report.py` (`T-D9`)."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
from scripts.agent_check_lib.token_parser import analyze_transcript
from scripts.agent_token_report import (
    aggregate_reports,
    format_markdown,
)
from scripts.agent_token_report import main as report_main


def _write_jsonl(path: Path, records: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


def _planner(
    model: str,
    fresh: int,
    cached: int,
    out: int,
    calls: Sequence[Mapping[str, object]] | None = None,
) -> dict[str, object]:
    rec: dict[str, object] = {
        "type": "PLANNER_RESPONSE",
        "model": model,
        "input_tokens": fresh,
        "cache_read_tokens": cached,
        "output_tokens": out,
    }
    if calls is not None:
        rec["tool_calls"] = list(calls)
    return rec


def test_token_report_graceful_skip_when_env_unset_or_missing_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    assert report_main([]) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "SKIP: ORCIA_TRANSCRIPTS_DIR not set" in captured.err

    missing = tmp_path / "no_such_dir"
    assert report_main(["--transcripts-dir", str(missing)]) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "SKIP: transcripts directory not found" in captured.err


def test_token_report_handles_edge_records_and_secondary_activities(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "transcripts"
    conv_file = tdir / "story_edge.jsonl"
    conv_file.parent.mkdir(parents=True)
    r1 = {
        "story": "32-2-edge",
        "tool_name": "read_file",
        "arguments": json.dumps({"Path": "docs/guide.md"}),
    }
    r2 = {
        "usage": {"input_tokens": 100, "output_tokens": 20},
        "tool_calls": [
            {"name": "write_file", "arguments": {"Path": "docs/guide.md"}},
            {"name": "run_command", "arguments": {"CommandLine": "ls -la"}},
            {"name": "call_mcp_tool", "arguments": {}},
            {"name": "manage_task", "arguments": {"Action": "kill"}},
            {"name": "custom_tool", "arguments": {}},
        ],
    }
    lines = ["{not-json", '"scalar-line"', json.dumps(r1), json.dumps(r2)]
    conv_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert (
        report_main(
            [
                "--transcripts-dir",
                str(tdir),
                "--conv",
                "story_edge",
                "--story",
                "32-2",
                "--format",
                "json",
            ]
        )
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["conversations_matched"] == 1
    assert data["turns"] == 2
    assert "read_docs" in data["activity_breakdown"]
    assert "write_docs" in data["activity_breakdown"]


def test_token_report_parses_epic31_schema_activities_dupes_and_generated_reads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "transcripts"
    conv_dir = tdir / "32-1-coder-conv"
    r1 = {"Path": "apps/api/src/router.py", "StartLine": 1, "EndLine": 40}
    r2 = {"Path": "apps/api/src/router.py", "StartLine": 41, "EndLine": 80}
    tpath = "tests/unit/tooling/test_agent_check.py"
    gen_path = "packages/api-client/src/generated/index.ts"
    records: list[dict[str, object]] = [
        {
            "turn": 1,
            "story": "32-1-token-first",
            "usage": {
                "prompt_tokens": 250000,
                "prompt_tokens_details": {"cached_tokens": 235000},
                "completion_tokens": 1200,
            },
            "tool_calls": [{"name": "read_file", "arguments": {"Path": "apps/api/src/main.py"}}],
        },
        {
            "turn": 2,
            "usage": {
                "input_tokens": 10000,
                "cache_read_input_tokens": 240000,
                "output_tokens": 800,
            },
            "tool_calls": [
                {"name": "read_file", "arguments": {"Path": "apps/api/src/main.py"}},
                {"name": "read_file", "arguments": {"Path": gen_path}},
            ],
        },
        {
            "turn": 3,
            "usage": {
                "fresh_input_tokens": 5000,
                "cached_input_tokens": 245000,
                "output_tokens": 600,
            },
            "tool_calls": [
                {"name": "read_file", "arguments": r1},
                {"name": "read_file", "arguments": r2},
                {"name": "edit_file", "arguments": {"Path": "apps/api/src/main.py"}},
            ],
        },
        {
            "turn": 4,
            "usage": {
                "fresh_input_tokens": 4000,
                "cached_input_tokens": 246000,
                "output_tokens": 500,
            },
            "tool_calls": [
                {"name": "write_file", "arguments": {"Path": tpath}},
                {"name": "read_file", "arguments": {"Path": tpath}},
            ],
        },
        {
            "turn": 5,
            "usage": {
                "fresh_input_tokens": 3000,
                "cached_input_tokens": 247000,
                "output_tokens": 400,
            },
            "tool_calls": [
                {
                    "name": "run_command",
                    "arguments": {"CommandLine": ".venv/bin/python scripts/agent_check.py full"},
                },
            ],
        },
        {
            "turn": 6,
            "usage": {
                "fresh_input_tokens": 2000,
                "cached_input_tokens": 248000,
                "output_tokens": 300,
            },
            "tool_calls": [
                {"name": "manage_task", "arguments": {"Action": "status", "TaskId": "t1"}}
            ],
        },
        {
            "turn": 7,
            "usage": {
                "fresh_input_tokens": 1000,
                "cached_input_tokens": 249000,
                "output_tokens": 200,
            },
            "tool_calls": [],
        },
    ]
    _write_jsonl(conv_dir / "transcript_full.jsonl", records)
    _write_jsonl(
        tdir / "31-5-other" / "transcript.jsonl",
        [
            {
                "turn": 1,
                "usage": {"fresh_input_tokens": 100, "cached_input_tokens": 0, "output_tokens": 10},
            }
        ],
    )

    monkeypatch.setenv("ORCIA_TRANSCRIPTS_DIR", str(tdir))
    assert report_main(["--conv", "32-1-coder-conv", "--story", "32-1", "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload["conversations_matched"] == 1
    assert payload["turns"] == 7
    assert payload["fresh_input_tokens"] == 40000
    assert payload["cached_input_tokens"] == 1710000
    assert payload["output_tokens"] == 4000
    assert payload["total_read_file_calls"] == 6
    assert payload["duplicate_read_file_calls"] == 1
    assert payload["duplicate_read_rate"] == pytest.approx(1 / 6, abs=1e-4)
    assert payload["generated_full_read_count"] == 1

    acts = payload["activity_breakdown"]
    assert acts["read_src"]["turns"] == 2
    assert acts["write_src"]["turns"] == 1
    assert acts["write_test"]["turns"] == 1
    assert acts["run_test_or_check"]["turns"] == 1
    assert acts["poll_task"]["turns"] == 1
    assert acts["no_tool_turn"]["turns"] == 1

    assert report_main(["--conv", "32-1-coder-conv", "--format", "markdown"]) == 0
    md_out = capsys.readouterr().out
    assert "Token Telemetry Report" in md_out
    assert "Duplicate" in md_out
    assert "run_test_or_check" in md_out


def test_token_report_antigravity_planner_response_cache_read_and_multi_conv(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    _write_jsonl(
        tdir / "aaaa1111-conv" / ".system_generated" / "logs" / "transcript_full.jsonl",
        [
            {"type": "SYSTEM_MESSAGE", "content": "brief"},
            {
                "type": "PLANNER_RESPONSE",
                "input_tokens": 20000,
                "cache_read_tokens": 230000,
                "output_tokens": 900,
                "tool_calls": "[{'name': 'run_command', 'args': {'CommandLine': 'pytest -q'}}]",
            },
            {"type": "GENERIC", "content": "tool result"},
        ],
    )
    _write_jsonl(
        tdir / "aaaa1111-conv" / ".system_generated" / "logs" / "chunks" / "001.jsonl",
        [{"type": "PLANNER_RESPONSE", "input_tokens": 999999, "cache_read_tokens": 0}],
    )
    b_calls = [{"name": "read_file", "args": {"Path": "apps/api/src/a.py"}}]
    _write_jsonl(
        tdir / "bbbb2222-conv" / ".system_generated" / "logs" / "transcript.jsonl",
        [_planner("flash", 5000, 95000, 300, b_calls)],
    )
    argv = ["--transcripts-dir", str(tdir), "--conv", "aaaa1111", "--conv", "bbbb2222"]
    rc = report_main([*argv, "--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["conversations_matched"] == 2
    assert data["matched_conv_ids"] == ["aaaa1111-conv", "bbbb2222-conv"]
    assert data["turns"] == 2
    assert data["fresh_input_tokens"] == 25000
    assert data["cached_input_tokens"] == 325000
    assert data["total_input_tokens"] == 350000
    assert data["avg_context_per_turn"] == 175000
    assert data["output_tokens"] == 1200
    assert data["activity_breakdown"]["run_test_or_check"]["turns"] == 1
    assert data["activity_breakdown"]["read_src"]["turns"] == 1


@pytest.mark.parametrize(
    ("cmd", "expected_act"),
    [
        (".venv/bin/python scripts/agent_check.py search foo", "shell_explore"),
        (".venv/bin/python scripts/agent_check.py preflight --story s.md", "shell_explore"),
        (".venv/bin/python scripts/agent_check.py run -- ls -la", "shell_explore"),
        (".venv/bin/python scripts/agent_check.py run -- pytest -q", "run_test_or_check"),
        (".venv/bin/python scripts/agent_check.py gate --profile pre-merge", "run_test_or_check"),
        (".venv/bin/python scripts/agent_check.py full", "run_test_or_check"),
        (".venv/bin/python scripts/check_agent_rules.py", "run_test_or_check"),
        (".venv/bin/python scripts/lint_agent_governance.py", "run_test_or_check"),
        (".venv/bin/python scripts/check_implementation_docs.py", "run_test_or_check"),
        (".venv/bin/python scripts/generate_test_fixture_index.py --check", "run_test_or_check"),
        (".venv/bin/python scripts/export_openapi.py --check", "run_test_or_check"),
        (".venv/bin/python scripts/generate_vitest_openapi_mocks.py --check", "run_test_or_check"),
    ],
)
def test_token_parser_classifies_agent_check_subcommands_and_governance_scripts(
    tmp_path: Path, cmd: str, expected_act: str
) -> None:
    path = tmp_path / "conv" / "transcript.jsonl"
    call = [{"name": "run_command", "arguments": {"CommandLine": cmd}}]
    _write_jsonl(path, [_planner("flash", 100, 0, 10, call)])
    assert analyze_transcript(path).activity_turns[expected_act] == 1


@pytest.mark.parametrize(
    ("read_path", "expect_gen", "expect_r02"),
    [
        ("apps/web/dist/index.js", 0, 1),
        ("packages/api-client/dist/index.js", 0, 1),
        ("docs/product/capabilities.yaml", 0, 1),
        ("apps/web/src/generated/x.ts", 1, 1),
        ("docs/implementation-artifacts/archive-v6/old.md", 0, 1),
        ("docs/implementation-artifacts/archive-v6/sprint-status.yaml", 0, 1),
        ("docs/implementation-artifacts/archive-v6/sprint-status-epics-01-32-archive.yaml", 0, 1),
        ("docs/implementation-artifacts/tech-lead-reports/archive-v6/old-tlr.md", 0, 1),
        ("docs/implementation-artifacts/archive-v60/doc.md", 0, 0),
        (
            "docs/implementation-artifacts/bmad/archive/epic-test-estate-optimization/epic-test-estate-optimization.md",
            0,
            1,
        ),
        ("docs/implementation-artifacts/bmad/backlog/tickets.toml", 0, 0),
    ],
)
def test_token_parser_counts_r_read_02_full_reads(
    tmp_path: Path, read_path: str, expect_gen: int, expect_r02: int
) -> None:
    path = tmp_path / "conv" / "transcript.jsonl"
    call = [{"name": "read_file", "arguments": {"Path": read_path}}]
    _write_jsonl(path, [_planner("flash", 100, 0, 10, call)])
    stats = analyze_transcript(path)
    assert stats.r_read_02_full_read_count == expect_r02
    assert stats.generated_full_read_count == expect_gen
    bounded = [{"name": "read_file", "args": {"Path": read_path, "StartLine": 1, "EndLine": 10}}]
    _write_jsonl(path, [_planner("flash", 100, 0, 10, bounded)])
    assert analyze_transcript(path).r_read_02_full_read_count == 0


@pytest.mark.parametrize(("header_tag", "query_story"), [("33-2b", "33.2b"), ("33.2b", "33-2b")])
def test_token_report_story_scan_checks_50_lines_and_normalizes_separators(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], header_tag: str, query_story: str
) -> None:
    tdir = tmp_path / "transcripts"
    records: list[dict[str, object]] = [
        {"type": "GENERIC", "content": f"pad-{i}"} for i in range(44)
    ]
    records.append({**_planner("flash", 250, 0, 25, []), "content": f"Story {header_tag} run"})
    _write_jsonl(tdir / "conv-a" / "transcript.jsonl", records)
    rc = report_main(
        [
            "--transcripts-dir",
            str(tdir),
            "--conv",
            "conv-a",
            "--story",
            query_story,
            "--format",
            "json",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["conversations_matched"] == 1
    assert payload["turns"] == 1


def test_token_report_weighted_cost_model_across_tiers_and_markdown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "transcripts"
    _write_jsonl(
        tdir / "conv-tiers" / "transcript.jsonl",
        [
            _planner("gemini-4-hydrogen-tiered-high", 1000, 2000, 100),
            _planner("gemini-4-hydrogen-high", 1000, 2000, 100),
            _planner("gemini-4-neon-high", 500, 1000, 50),
            _planner("gemini-4-carbon-high", 1000, 2000, 100),
        ],
    )
    assert (
        report_main(["--transcripts-dir", str(tdir), "--conv", "conv-tiers", "--format", "json"])
        == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["weighted_cost_units"] == pytest.approx(9200.0)
    expected_tiers = {
        "router": 0.0,
        "quick": 3200.0,
        "standard": 1200.0,
        "deep": 4800.0,
        "unknown": 0.0,
    }
    assert data["weighted_cost_by_tier"] == expected_tiers
    models = data["model_breakdown"]
    for m_name, exp_tier, exp_units in (
        ("gemini-4-hydrogen-tiered-high", "quick", 1600.0),
        ("gemini-4-hydrogen-high", "quick", 1600.0),
        ("gemini-4-neon-high", "standard", 1200.0),
        ("gemini-4-carbon-high", "deep", 4800.0),
    ):
        assert models[m_name]["tier"] == exp_tier
        assert models[m_name]["weighted_cost_units"] == pytest.approx(exp_units)
    assert sum(m["cost_share_pct"] for m in models.values()) == pytest.approx(100.0, abs=0.05)

    assert (
        report_main(
            ["--transcripts-dir", str(tdir), "--conv", "conv-tiers", "--format", "markdown"]
        )
        == 0
    )
    md = capsys.readouterr().out
    assert "Weighted Cost: `9,200.00` units (deep/pro share `52.2%`)" in md
    assert (
        "| Model | Tier | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |"
        in md
    )
    assert "| `gemini-4-carbon-high` | `deep` | 1 | 3,000 | 66.7% | 100 | 4,800.00 | 52.2% |" in md


def test_token_report_custom_cost_config_override(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "transcripts"
    _write_jsonl(
        tdir / "conv-custom" / "transcript.jsonl",
        [
            _planner("gemini-4-neon-high", 100, 400, 50),
            _planner("gemini-4-carbon-high", 100, 400, 50),
        ],
    )
    cfg = tmp_path / "cost_cfg.json"
    cfg_data = {
        "cached_input_weight": 0.25,
        "output_weight": 2.0,
        "tier_multipliers": {"standard": 2.0, "pro": 5.0},
    }
    cfg.write_text(json.dumps(cfg_data), encoding="utf-8")
    rc = report_main(
        [
            "--transcripts-dir",
            str(tdir),
            "--conv",
            "conv-custom",
            "--cost-config",
            str(cfg),
            "--format",
            "json",
        ]
    )
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["weighted_cost_units"] == pytest.approx(2100.0)
    expected = {"router": 0.0, "quick": 0.0, "standard": 600.0, "deep": 1500.0, "unknown": 0.0}
    assert data["weighted_cost_by_tier"] == expected


def test_token_report_fails_closed_without_conv_and_supports_env_plan_and_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    plan_id = "11111111-aaaa-1111-1111-111111111111"
    exec_id = "22222222-bbbb-2222-2222-222222222222"
    sub_id = "33333333-cccc-3333-3333-333333333333"
    old_id = "44444444-dddd-4444-4444-444444444444"
    _write_jsonl(tdir / plan_id / "transcript.jsonl", [_planner("flash", 100, 0, 10)])
    _write_jsonl(tdir / exec_id / "transcript.jsonl", [_planner("flash", 200, 0, 20)])
    sub_file = tdir / sub_id / "transcript.jsonl"
    _write_jsonl(
        sub_file,
        [{"type": "SYSTEM_MESSAGE", "content": f"sender={exec_id}"}, _planner("flash", 50, 0, 5)],
    )
    old_file = tdir / old_id / "transcript.jsonl"
    _write_jsonl(
        old_file,
        [{"type": "SYSTEM_MESSAGE", "content": f"sender={exec_id}"}, _planner("flash", 999, 0, 99)],
    )
    old_ts = time.time() - (72 * 3600)
    os.utime(old_file, (old_ts, old_ts))

    out_file = tmp_path / "report.json"
    out_file.write_text('{"stale": true}\n', encoding="utf-8")
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    rc_fail = report_main(
        ["--transcripts-dir", str(tdir), "--story", "any-story", "--output", str(out_file)]
    )
    assert rc_fail == 2
    assert "brain-wide --story sweeps are forbidden" in capsys.readouterr().err
    assert not out_file.exists()

    # Env fallback + --plan plan_conv_id + mtime-windowed subagent filtering
    plan_md = tmp_path / "story-1-plan.md"
    plan_md.write_text(
        f"---\ntitle: Test\nplan_conv_id: '{plan_id}'\n---\n\n# Plan\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("ANTIGRAVITY_CONVERSATION_ID", exec_id)
    rc_ok = report_main(
        ["--transcripts-dir", str(tdir), "--plan", str(plan_md), "--format", "json"]
    )
    assert rc_ok == 0
    payload = json.loads(capsys.readouterr().out)
    assert sorted(payload["matched_conv_ids"]) == sorted([plan_id, exec_id, sub_id])
    assert old_id not in payload["matched_conv_ids"]
    assert payload["fresh_input_tokens"] == 350


def test_token_report_cliff_excess_wtu_and_markdown(tmp_path: Path) -> None:
    tdir = tmp_path / "brain"
    conv_file = tdir / "conv-cliff" / "transcript.jsonl"
    _write_jsonl(
        conv_file,
        [
            _planner("gemini-4-carbon-high", 10_000, 90_000, 100),  # turn 1: ignored for cliff
            _planner("gemini-4-carbon-high", 60_000, 5_000, 100),  # cliff (deep 3.0x)
            _planner("gemini-4-hydrogen-high", 80_000, 10_000, 50),  # cliff (quick 1.0x)
            _planner("gemini-4-carbon-high", 10_000, 90_000, 50),  # non-cliff
        ],
    )
    stats = analyze_transcript(conv_file)
    assert stats.kv_cache_cliff_count == 2
    assert stats.model_cliff_fresh_input_tokens["gemini-4-carbon-high"] == 60_000
    assert stats.model_cliff_fresh_input_tokens["gemini-4-hydrogen-high"] == 80_000

    report = aggregate_reports([stats])
    # (60000 * 0.9 * 3.0) + (80000 * 0.9 * 1.0) = 162000.0 + 72000.0 = 234000.0
    assert report["cliff_excess_wtu"] == pytest.approx(234000.0)
    md = format_markdown(report)
    assert (
        "- Session Hygiene: KV-Cache cliffs `2`, `&&` chains `0`, "
        "raw `grep`/`rg` `0`, cliff excess `234,000.00` WtU"
    ) in md


def test_token_report_project_id_sqlite_and_jsonl_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    epic_id = "aaaaaaaa-1111-1111-1111-111111111111"
    git_id = "bbbbbbbb-2222-2222-2222-222222222222"
    sqlite_only_id = "eeeeeeee-5555-5555-5555-555555555555"
    prefix_id = "ffffffff-6666-6666-6666-666666666666"
    other_id = "cccccccc-3333-3333-3333-333333333333"
    ambient_id = "dddddddd-4444-4444-4444-444444444444"
    proj_uuid = "99999999-aaaa-bbbb-cccc-1234567890ab"

    _write_jsonl(
        tdir / epic_id / "transcript.jsonl",
        [
            {"type": "SYSTEM_MESSAGE", "content": f"project_id={proj_uuid}"},
            _planner("flash", 100, 0, 10),
        ],
    )
    _write_jsonl(
        tdir / git_id / "transcript.jsonl",
        [{"type": "SYSTEM_MESSAGE", "project_id": proj_uuid}, _planner("flash", 250, 0, 20)],
    )
    _write_jsonl(tdir / sqlite_only_id / "transcript.jsonl", [_planner("flash", 100, 0, 10)])
    _write_jsonl(
        tdir / prefix_id / "transcript.jsonl",
        [
            {
                "type": "SYSTEM_MESSAGE",
                "project_id": f"{proj_uuid}-extra",
                "content": f"{proj_uuid}-extra",
            },
            _planner("flash", 500, 0, 50),
        ],
    )
    _write_jsonl(tdir / other_id / "transcript.jsonl", [_planner("flash", 900, 0, 90)])
    _write_jsonl(tdir / ambient_id / "transcript.jsonl", [_planner("flash", 700, 0, 70)])

    db_path = tmp_path / "conversation_summaries.db"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE conversation_summaries "
            "(conversation_id TEXT PRIMARY KEY, project_id TEXT)"
        )
        conn.executemany(
            "INSERT INTO conversation_summaries (conversation_id, project_id) VALUES (?, ?)",
            [
                (epic_id, proj_uuid),
                (git_id, proj_uuid),
                (sqlite_only_id, proj_uuid),
                (other_id, "other-proj"),
            ],
        )

    # Ambient ANTIGRAVITY_CONVERSATION_ID must be ignored when --project-id is set
    monkeypatch.setenv("ANTIGRAVITY_CONVERSATION_ID", ambient_id)
    rc = report_main(
        [
            "--transcripts-dir",
            str(tdir),
            "--project-id",
            proj_uuid,
            "--summaries-db",
            str(db_path),
            "--format",
            "json",
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert sorted(payload["matched_conv_ids"]) == sorted([epic_id, git_id, sqlite_only_id])
    assert payload["fresh_input_tokens"] == 450

    # Missing DB falls back to JSONL head scan (excludes sqlite_only_id & prefix_id)
    missing_db = tmp_path / "does_not_exist.db"
    rc_fb = report_main(
        [
            "--transcripts-dir",
            str(tdir),
            "--project-id",
            proj_uuid,
            "--summaries-db",
            str(missing_db),
            "--format",
            "json",
        ]
    )
    assert rc_fb == 0
    fb_payload = json.loads(capsys.readouterr().out)
    assert sorted(fb_payload["matched_conv_ids"]) == sorted([epic_id, git_id])

    # Whitespace-only --project-id without --conv must fail closed (exit 2)
    assert report_main(["--transcripts-dir", str(tdir), "--project-id", "   "]) == 2
    assert "ERROR:" in capsys.readouterr().err

    # Unknown --project-id must return 0 matched (no directory-wide sweep)
    rc_empty = report_main(
        [
            "--transcripts-dir",
            str(tdir),
            "--project-id",
            "00000000-0000-0000-0000-000000000000",
            "--summaries-db",
            str(db_path),
            "--strict",
        ]
    )
    assert rc_empty == 1
    assert "0 transcript files matched" in capsys.readouterr().out


def test_token_report_sub50k_kv_cliff_threshold_and_excess_wtu(tmp_path: Path) -> None:
    from scripts.agent_check_lib.token_parser import KV_CLIFF_FRESH_MIN

    assert KV_CLIFF_FRESH_MIN == 25_000
    conv_file = tmp_path / "brain" / "conv-sub50k" / "transcript.jsonl"
    _write_jsonl(
        conv_file,
        [
            _planner("gemini-helium-high", 40_000, 0, 100),  # turn 1: ignored
            _planner("gemini-helium-high", 24_999, 0, 100),  # below 25k: ignored
            _planner("gemini-helium-high", 25_000, 0, 100),  # exact threshold: cliff
            _planner("gemini-helium-high", 43_393, 0, 100),  # sub-50k handoff: cliff
        ],
    )
    stats = analyze_transcript(conv_file)
    assert stats.kv_cache_cliff_count == 2
    assert stats.model_cliff_fresh_input_tokens["gemini-helium-high"] == 68_393
    report = aggregate_reports([stats])
    assert report["cliff_excess_wtu"] == pytest.approx(68_393 * 0.9)


def test_token_report_default_brain_fallback_for_explicit_conv_and_project_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_home = tmp_path / "home"
    brain_dir = fake_home / ".gemini" / "antigravity" / "brain"
    conv_id = "12345678-1111-2222-3333-444444444444"
    proj_id = "87654321-aaaa-bbbb-cccc-dddddddddddd"
    _write_jsonl(
        brain_dir / conv_id / ".system_generated" / "logs" / "transcript.jsonl",
        [
            {"type": "USER_INPUT", "content": f"project_id={proj_id}"},
            _planner("gemini-helium-high", 100, 50, 10),
        ],
    )
    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    monkeypatch.setattr(Path, "home", lambda: fake_home)

    # No explicit --conv or --project-id still emits SKIP
    assert report_main([]) == 0
    assert "SKIP: ORCIA_TRANSCRIPTS_DIR not set" in capsys.readouterr().err

    # Explicit --conv falls back to ~/.gemini/antigravity/brain
    assert report_main(["--conv", conv_id, "--format", "json"]) == 0
    conv_payload = json.loads(capsys.readouterr().out)
    assert conv_payload["matched_conv_ids"] == [conv_id]

    # Explicit --project-id falls back to ~/.gemini/antigravity/brain
    missing_db = tmp_path / "no-summaries.db"
    assert (
        report_main(
            ["--project-id", proj_id, "--summaries-db", str(missing_db), "--format", "json"]
        )
        == 0
    )
    proj_payload = json.loads(capsys.readouterr().out)
    assert proj_payload["matched_conv_ids"] == [conv_id]

    # When fallback dir does not exist, explicit --conv emits SKIP
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "missing-home")
    assert report_main(["--conv", conv_id]) == 0
    assert "SKIP: ORCIA_TRANSCRIPTS_DIR not set" in capsys.readouterr().err


def test_default_transcripts_dir_plan_and_env_conv_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from scripts.agent_check_lib.token_discovery import (
        default_transcripts_dir,
        resolve_transcripts_dir,
    )

    fake_home = tmp_path / "home"
    brain_dir = fake_home / ".gemini" / "antigravity" / "brain"
    conv_id = "aaaaaaaa-1111-2222-3333-444444444444"
    _write_jsonl(
        brain_dir / conv_id / ".system_generated" / "logs" / "transcript.jsonl",
        [_planner("gemini-helium-high", 120, 30, 15)],
    )
    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    monkeypatch.setattr(Path, "home", lambda: fake_home)

    assert default_transcripts_dir() == brain_dir
    plan_md = tmp_path / "story-4-plan.md"
    plan_md.write_text(f"---\ntitle: T\nplan_conv_id: '{conv_id}'\n---\n", encoding="utf-8")
    assert resolve_transcripts_dir(None, None, plan_path=plan_md) == brain_dir
    assert resolve_transcripts_dir(None, None, env_conv_id=conv_id) == brain_dir

    # --plan fallback auto-resolves default brain dir
    assert report_main(["--plan", str(plan_md), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["matched_conv_ids"] == [conv_id]

    # ANTIGRAVITY_CONVERSATION_ID fallback auto-resolves default brain dir
    monkeypatch.setenv("ANTIGRAVITY_CONVERSATION_ID", conv_id)
    assert report_main(["--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["matched_conv_ids"] == [conv_id]

    # Absent brain dir returns None
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "no-home")
    assert default_transcripts_dir() is None
    assert resolve_transcripts_dir(None, None, plan_path=plan_md) is None
    assert resolve_transcripts_dir(None, None, env_conv_id=conv_id) is None


def test_token_kpi_shared_conv_helpers_and_exec_conv_ids_merge(tmp_path: Path) -> None:
    from scripts.agent_check_lib.token_kpi import (
        PLACEHOLDER_CONV_IDS,
        extract_conv_ids_field,
        extract_exec_conv_ids,
        resolve_report_conv_ids,
        validate_conv_id_list,
    )

    for token in ("", "tbd", "none", "null", "n/a", "unknown"):
        assert token in PLACEHOLDER_CONV_IDS

    assert extract_conv_ids_field({"plan_conv_id": ["p1", "p2, p1"]}, "plan_conv_id") == [
        "p1",
        "p2",
    ]
    assert extract_conv_ids_field({"exec_conv_ids": "e1, e2, e1"}, "exec_conv_ids") == [
        "e1",
        "e2",
    ]
    assert extract_conv_ids_field({}, "exec_conv_ids") == []

    assert validate_conv_id_list([], field_name="plan_conv_id", required=True) == [
        "Missing or placeholder `plan_conv_id` in YAML frontmatter."
    ]
    assert validate_conv_id_list([], field_name="exec_conv_ids", required=False) == []
    for bad in ("", "TBD", "<uuid>", "none"):
        assert validate_conv_id_list([bad], field_name="plan_conv_id", required=True) == [
            "Missing or placeholder `plan_conv_id` in YAML frontmatter."
        ]
        assert validate_conv_id_list(
            ["valid", bad], field_name="exec_conv_ids", required=False
        ) == ["Placeholder `exec_conv_ids` in YAML frontmatter."]
    assert validate_conv_id_list(["uuid-1", "uuid-2"], field_name="plan_conv_id") == []

    list_plan = tmp_path / "list-plan.md"
    list_plan.write_text(
        "---\nplan_conv_id: 'plan-1'\nexec_conv_ids: ['exec-a', 'exec-b']\n---\n",
        encoding="utf-8",
    )
    assert extract_exec_conv_ids(list_plan) == ["exec-a", "exec-b"]
    assert resolve_report_conv_ids(
        ["exec-b,exec-c"], plan_path=list_plan, env_conv_id="env-ignored"
    ) == ["plan-1", "exec-a", "exec-b", "exec-c"]

    csv_plan = tmp_path / "csv-plan.md"
    csv_plan.write_text(
        "---\nplan_conv_id: 'plan-1'\nexec_conv_ids: 'exec-a, exec-b'\n---\n",
        encoding="utf-8",
    )
    assert extract_exec_conv_ids(csv_plan) == ["exec-a", "exec-b"]
    assert resolve_report_conv_ids(None, plan_path=csv_plan, env_conv_id="exec-b,env-1") == [
        "plan-1",
        "exec-a",
        "exec-b",
        "env-1",
    ]
