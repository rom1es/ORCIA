"""Hermetic L1a unit tests for `scripts/agent_finops_audit.py` and forensics helpers."""

from __future__ import annotations

import json
import sqlite3
import subprocess
from pathlib import Path
from typing import Any

import pytest
from scripts.agent_check_lib.finops_audit_forensics import (
    analyze_transcript_forensics,
    compute_tlr_attribution,
    evaluate_wave3_compliance,
    lookup_conversation_metadata,
    resolve_project_by_name,
)
from scripts.agent_check_lib.finops_audit_meta import (
    _normalize_uri_path,
    _parse_workspace_uris,
    list_projects,
    resolve_current_worktree_root,
    resolve_project_by_worktree,
)
from scripts.agent_check_lib.finops_audit_render import (
    format_audit_markdown,
    format_projects_markdown,
)
from scripts.agent_check_lib.token_discovery import exclude_active_conversation
from scripts.agent_check_lib.token_parser import (
    analyze_transcript,
    is_async_task_wakeup_message,
)
from scripts.agent_token_report import CostModelConfig, aggregate_reports

from scripts import agent_finops_audit

from ._finops_audit_fixtures import setup_workflow_fixture

REPO_ROOT = Path(__file__).resolve().parents[3]


def _write_jsonl(path: Path, records: list[dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return path


def _make_summaries_db(db_path: Path, rows: list[tuple[str, str, str, str, int, str]]) -> Path:
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE conversation_summaries ("
        "conversation_id TEXT PRIMARY KEY, title TEXT, project_id TEXT, "
        "workspace_uris TEXT, step_count INTEGER, last_modified_time TEXT)"
    )
    conn.executemany(
        "INSERT INTO conversation_summaries VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()
    return db_path


def _cmd(line: str) -> dict[str, Any]:
    return {"name": "run_command", "arguments": {"CommandLine": line}}


def _turn(
    step: int,
    ts: str,
    model: str,
    fresh: int,
    cached: int,
    out: int,
    tools: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "step_index": step,
        "type": "PLANNER_RESPONSE",
        "created_at": f"2026-12-19T{ts}Z",
        "model": model,
        "input_tokens": fresh,
        "cache_read_tokens": cached,
        "output_tokens": out,
        "tool_calls": tools,
    }


def _sample_records() -> list[dict[str, Any]]:
    return [
        {"step_index": 0, "type": "USER_INPUT", "content": "Audit and fix story 1"},
        _turn(
            1,
            "08:00:00",
            "gemini-4-neon-high",
            20_000,
            0,
            500,
            [
                _cmd(".venv/bin/python scripts/agent_check.py phase0 --story s1.md"),
                _cmd(".venv/bin/python scripts/scout_pack.py --story s1"),
                {"name": "exit_plan_mode", "arguments": {"plan": "x" * 800}},
            ],
        ),
        {
            "step_index": 2,
            "type": "GENERIC",
            "status": "ERROR",
            "content": "agent_search.py: error: unrecognized arguments: --query foo",
        },
        _turn(
            3,
            "08:00:10",
            "gemini-helium-high",
            30_000,
            2_000,
            1_600,
            [
                _cmd(
                    ".venv/bin/python scripts/agent_check.py "
                    "gate --profile post-worker --files a.py"
                ),
                _cmd(".venv/bin/python scripts/agent_check.py fmt-check a.py"),
            ],
        ),
        _turn(
            4,
            "08:00:20",
            "gemini-helium-high",
            28_000,
            1_000,
            200,
            [
                _cmd(".venv/bin/python scripts/agent_check.py stage-diff --base HEAD"),
                {
                    "name": "invoke_subagent",
                    "arguments": {
                        "Role": "Edge-case reviewer",
                        "Prompt": "Run edge-case-hunter and verification-gap on diff",
                    },
                },
            ],
        ),
        _turn(
            5,
            "08:10:00",
            "gemini-helium-high",
            32_000,
            0,
            300,
            [_cmd(".venv/bin/python scripts/agent_check.py close-story --story s1.md")],
        ),
        {"step_index": 6, "type": "SYSTEM_MESSAGE", "content": "[plan review] handback"},
        _turn(7, "08:10:15", "gemini-4-neon-high", 35_000, 0, 250, []),
        {"step_index": 8, "type": "USER_INPUT", "content": "merge on main"},
        _turn(
            9,
            "08:10:30",
            "gemini-4-neon-high",
            36_000,
            0,
            150,
            [_cmd(".venv/bin/python scripts/agent_check.py fmt-fix a.py")],
        ),
    ]


def test_forensics_matches_token_report_and_classifies_cliffs(tmp_path: Path) -> None:
    tp = _write_jsonl(
        tmp_path / "conv-11111111" / ".system_generated" / "logs" / "transcript_full.jsonl",
        _sample_records(),
    )
    cfg = CostModelConfig()
    report = aggregate_reports([analyze_transcript(tp)], cost_config=cfg)
    forensics = analyze_transcript_forensics(tp, cfg)

    assert forensics["conv_id"] == "conv-11111111"
    assert forensics["turns"] == report["turns"] == 6
    assert forensics["wtu"] == pytest.approx(report["weighted_cost_units"], abs=0.01)
    assert forensics["plan_turns"] == 1
    assert forensics["exec_turns"] == 5
    assert forensics["exit_plan_mode_count"] == 1
    assert forensics["max_plan_est_tokens"] == 200
    assert forensics["user_input_count"] == 2
    assert forensics["post_close_tail_turns"] == 1
    assert forensics["post_close_tail_wtu"] > 0

    triggers = [c["trigger_category"] for c in forensics["cliffs"]]
    assert triggers == [
        "model_switch_plan_to_exec",
        "post_exit_plan_mode_prefix",
        "idle_ttl_expiry",
        "model_switch_plan_review",
        "other_cold_miss",
    ]
    assert len(forensics["cliffs"]) == report["kv_cache_cliff_count"]
    cliff_sum = sum(c["excess_wtu"] for c in forensics["cliffs"])
    assert cliff_sum == pytest.approx(report["cliff_excess_wtu"], abs=0.05)

    assert forensics["lifecycle_counts"] == {
        "close_story": 1,
        "gate_post_worker": 1,
        "gate_pre_merge": 0,
        "fmt_check": 1,
        "fmt_fix": 1,
        "stage_diff": 1,
        "phase0": 1,
        "scout_pack": 1,
    }
    assert forensics["error_tool_count"] == 1
    assert forensics["wrong_flag_errors"] == 1
    assert len(forensics["error_previews"]) == 1
    assert forensics["review_lenses"] == ["edge-case-hunter", "verification-gap"]
    assert len(forensics["verbose_output_turns"]) == 1
    assert forensics["verbose_output_turns"][0]["step_index"] == 3
    assert len(forensics["top_turns"]) == 5


def test_sqlite_lookup_and_large_project_guard(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    tdir.mkdir()
    for cid in ("aaaa-1111", "bbbb-2222", "cccc-3333"):
        _write_jsonl(
            tdir / cid / ".system_generated" / "logs" / "transcript_full.jsonl",
            [
                {
                    "step_index": 0,
                    "type": "PLANNER_RESPONSE",
                    "model": "gemini-4-neon-high",
                    "input_tokens": 1000,
                    "cache_read_tokens": 500,
                    "output_tokens": 100,
                }
            ],
        )
    db = _make_summaries_db(
        tmp_path / "conversation_summaries.db",
        [
            (
                "aaaa-1111",
                "First audit",
                "proj-rag",
                "file:///repo/ORCIA-source-code-rag",
                10,
                "2026-12-19",
            ),
            (
                "bbbb-2222",
                "Second audit",
                "proj-rag",
                "file:///repo/ORCIA-source-code-rag",
                12,
                "2026-12-19",
            ),
            ("cccc-3333", "Other", "proj-shared", "file:///repo/ORCIA", 5, "2026-12-19"),
        ],
    )

    resolved = resolve_project_by_name(db, "orcia-source-code-rag")
    assert resolved == ("proj-rag", 2, "file:///repo/ORCIA-source-code-rag")

    meta, counts = lookup_conversation_metadata(db, ["aaaa-1111", "cccc-3333"])
    assert meta["aaaa-1111"]["title"] == "First audit"
    assert counts == {"proj-rag": 2, "proj-shared": 1}

    # Blocked when > max-project-convs without --allow-large-project
    rc_blocked = agent_finops_audit.main(
        [
            "--project-name",
            "source-code-rag",
            "--transcripts-dir",
            str(tdir),
            "--summaries-db",
            str(db),
            "--max-project-convs",
            "1",
            "--no-tlr",
        ]
    )
    assert rc_blocked == 2
    assert "exceeds --max-project-convs=1" in capsys.readouterr().err

    # Succeeds when --allow-large-project is passed
    out_json = tmp_path / "out.json"
    rc_ok = agent_finops_audit.main(
        [
            "--project-name",
            "source-code-rag",
            "--transcripts-dir",
            str(tdir),
            "--summaries-db",
            str(db),
            "--max-project-convs",
            "1",
            "--allow-large-project",
            "--no-tlr",
            "--format",
            "json",
            "--output",
            str(out_json),
        ]
    )
    assert rc_ok == 0
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["telemetry"]["conversations_matched"] == 2
    assert payload["scope"]["project_id"] == "proj-rag"


def test_tlr_attribution_and_compliance_matrix(tmp_path: Path) -> None:
    tlr_dir = tmp_path / "tlrs"
    tlr_dir.mkdir()
    (tlr_dir / "README.md").write_text("conv-aaaa Weighted Cost: `9999` units\n", encoding="utf-8")
    (tlr_dir / "story-1-tlr.md").write_text(
        "Session: `conv-aaaa`\n- Weighted Cost: `1,250.50` units\n",
        encoding="utf-8",
    )
    attr = compute_tlr_attribution(tlr_dir, ["conv-aaaa", "conv-bbbb"], 2000.0)
    assert attr["attributed_wtu"] == 1250.5
    assert attr["gap_wtu"] == 749.5
    assert attr["gap_pct"] == pytest.approx(37.48, abs=0.01)
    assert attr["matched_tlrs"] == [{"file": "story-1-tlr.md", "weighted_cost_wtu": 1250.5}]

    tp = _write_jsonl(
        tmp_path / "brain" / "conv-aaaa" / ".system_generated" / "logs" / "transcript_full.jsonl",
        _sample_records(),
    )
    cfg = CostModelConfig()
    report = aggregate_reports([analyze_transcript(tp)], cost_config=cfg)
    forensics = [analyze_transcript_forensics(tp, cfg)]
    rows = evaluate_wave3_compliance(report, forensics, stories_count=1)
    by_ctrl = {r["control"]: r["verdict"] for r in rows}
    assert by_ctrl["WtU / story"] == "PASS"
    assert by_ctrl["KV-cache cliffs"] == "WARN"
    assert by_ctrl["close-story retries"] == "PASS"
    assert by_ctrl["Split-brain inversions"] == "PASS"


def test_cli_markdown_strict_and_git_churn(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    _write_jsonl(
        tdir / "conv-zzzz" / ".system_generated" / "logs" / "transcript_full.jsonl",
        _sample_records(),
    )
    db = _make_summaries_db(
        tmp_path / "conversation_summaries.db",
        [("conv-zzzz", "Sample Fix", "ws-1", "file:///repo/ORCIA", 10, "2026-12-19")],
    )
    monkeypatch.setattr(
        subprocess,
        "check_output",
        lambda *_a, **_kw: " 4 files changed, 120 insertions(+), 30 deletions(-)\n",
    )

    rc = agent_finops_audit.main(
        [
            "--conv",
            "conv-zzzz",
            "--transcripts-dir",
            str(tdir),
            "--summaries-db",
            str(db),
            "--git-commit",
            "abc1234",
            "--no-tlr",
            "--format",
            "markdown",
        ]
    )
    assert rc == 0
    md = capsys.readouterr().out
    assert "### FinOps Forensic Bundle" in md
    assert "WtU / 1k LOC" in md
    assert "#### Wave 3 Compliance" in md
    assert "#### Exact KV-Cache Cliffs" in md
    assert "#### TLR §3.4 Attribution Gap" in md
    assert "`ws-1`" in md

    rc_strict = agent_finops_audit.main(
        [
            "--conv",
            "nonexistent-uuid",
            "--transcripts-dir",
            str(tdir),
            "--summaries-db",
            str(db),
            "--no-tlr",
            "--strict",
        ]
    )
    assert rc_strict == 1


def test_no_hardcoded_home_paths_in_new_files() -> None:
    targets = [
        REPO_ROOT / "scripts" / "agent_finops_audit.py",
        REPO_ROOT / "scripts" / "agent_check_lib" / "finops_audit_forensics.py",
        REPO_ROOT / "scripts" / "agent_check_lib" / "finops_audit_meta.py",
        REPO_ROOT / "scripts" / "agent_check_lib" / "finops_audit_render.py",
        *sorted((REPO_ROOT / ".agents" / "skills" / "orcia-finops-audit").rglob("*.md")),
    ]
    assert len(targets) == 7
    for path in targets:
        text = path.read_text(encoding="utf-8")
        assert "/home/" not in text, f"Found hardcoded /home/ path in {path}"


def test_async_task_wakeup_cliff_classification_and_precedence(tmp_path: Path) -> None:
    assert is_async_task_wakeup_message(
        {"type": "SYSTEM_MESSAGE", "content": "Done sender=conv-1/task-42 ok"}
    )
    assert is_async_task_wakeup_message(
        {"type": "SYSTEM_MESSAGE", "content": "Done SENDER=abc/TASK-9 ok"}
    )
    assert not is_async_task_wakeup_message(
        {
            "type": "SYSTEM_MESSAGE",
            "content": "sender=11111111-2222-3333-4444-555555555555 ping",
        }
    )
    assert not is_async_task_wakeup_message(
        {"type": "USER_INPUT", "content": "sender=conv-1/task-42"}
    )
    assert not is_async_task_wakeup_message(
        {"type": "PLANNER_RESPONSE", "content": "sender=conv-1/task-42"}
    )

    records = [
        _turn(1, "09:00:00", "gemini-helium-high", 10_000, 0, 100, []),
        # 1) Task wakeup + same-model cliff (gap < 300s) -> async_task_wakeup_cold_miss
        {"step_index": 2, "type": "SYSTEM_MESSAGE", "content": "bg sender=conv-1/task-1 done"},
        _turn(3, "09:00:30", "gemini-helium-high", 30_000, 0, 100, []),
        # 2) Task wakeup + model switch -> model_switch_* wins
        {"step_index": 4, "type": "SYSTEM_MESSAGE", "content": "bg sender=conv-1/task-2 done"},
        _turn(5, "09:00:40", "gemini-4-neon-high", 32_000, 0, 100, []),
        # 3) Task wakeup + idle gap >= 300s -> idle_ttl_expiry wins
        {"step_index": 6, "type": "SYSTEM_MESSAGE", "content": "bg sender=conv-1/task-3 done"},
        _turn(7, "09:06:00", "gemini-4-neon-high", 33_000, 0, 100, []),
        # 4) Task wakeup followed by USER_INPUT -> flag reset -> other_cold_miss
        {"step_index": 8, "type": "SYSTEM_MESSAGE", "content": "bg sender=conv-1/task-4 done"},
        {"step_index": 9, "type": "USER_INPUT", "content": "new question"},
        _turn(10, "09:06:10", "gemini-4-neon-high", 34_000, 0, 100, []),
        # 5) Task wakeup consumed by non-cliff LLM turn -> next cliff is other_cold_miss
        {"step_index": 11, "type": "SYSTEM_MESSAGE", "content": "bg sender=conv-1/task-5 done"},
        _turn(12, "09:06:20", "gemini-4-neon-high", 1_000, 34_000, 50, []),
        _turn(13, "09:06:30", "gemini-4-neon-high", 35_000, 0, 100, []),
        # 6) Plain UUID sender -> other_cold_miss
        {
            "step_index": 14,
            "type": "SYSTEM_MESSAGE",
            "content": "sender=11111111-2222-3333-4444-555555555555 msg",
        },
        _turn(15, "09:06:40", "gemini-4-neon-high", 36_000, 0, 100, []),
        # 7) Non-SYSTEM_MESSAGE with task sender text -> other_cold_miss
        {"step_index": 16, "type": "USER_INPUT", "content": "sender=conv-1/task-6"},
        _turn(17, "09:06:50", "gemini-4-neon-high", 37_000, 0, 100, []),
    ]
    tp = _write_jsonl(
        tmp_path / "conv-task-1" / ".system_generated" / "logs" / "transcript_full.jsonl",
        records,
    )
    stats = analyze_transcript(tp)
    forensics = analyze_transcript_forensics(tp, CostModelConfig())
    assert stats.async_task_wakeup_cliff_count == 1
    assert [c["trigger_category"] for c in forensics["cliffs"]] == [
        "async_task_wakeup_cold_miss",
        "model_switch_plan_review",
        "idle_ttl_expiry",
        "other_cold_miss",
        "other_cold_miss",
        "other_cold_miss",
        "other_cold_miss",
    ]

    # Timestamp-less JSONL (gap is None) still classifies wakeup cliff
    no_ts_records = [
        {
            "step_index": 1,
            "type": "PLANNER_RESPONSE",
            "model": "gemini-helium-high",
            "input_tokens": 10_000,
            "cache_read_tokens": 0,
            "output_tokens": 50,
        },
        {"step_index": 2, "type": "SYSTEM_MESSAGE", "content": "bg sender=conv-2/task-9"},
        {
            "step_index": 3,
            "type": "PLANNER_RESPONSE",
            "model": "gemini-helium-high",
            "input_tokens": 30_000,
            "cache_read_tokens": 0,
            "output_tokens": 50,
        },
    ]
    tp_no_ts = _write_jsonl(
        tmp_path / "conv-task-2" / ".system_generated" / "logs" / "transcript_full.jsonl",
        no_ts_records,
    )
    stats_no_ts = analyze_transcript(tp_no_ts)
    forensics_no_ts = analyze_transcript_forensics(tp_no_ts, CostModelConfig())
    assert stats_no_ts.async_task_wakeup_cliff_count == 1
    assert [c["trigger_category"] for c in forensics_no_ts["cliffs"]] == [
        "async_task_wakeup_cold_miss"
    ]

    # Task wakeup within 2 turns of exit_plan_mode yields to post_exit_plan_mode_prefix
    epm_tp = _write_jsonl(
        tmp_path / "conv-epm-wake" / ".system_generated" / "logs" / "transcript_full.jsonl",
        [
            _turn(
                1,
                "09:00:00",
                "gemini-helium-high",
                10_000,
                0,
                100,
                [{"name": "exit_plan_mode", "arguments": {"plan": "ok"}}],
            ),
            {"step_index": 2, "type": "SYSTEM_MESSAGE", "content": "bg sender=conv-1/task-1"},
            _turn(3, "09:00:10", "gemini-helium-high", 30_000, 0, 100, []),
        ],
    )
    assert [
        c["trigger_category"]
        for c in analyze_transcript_forensics(epm_tp, CostModelConfig())["cliffs"]
    ] == ["post_exit_plan_mode_prefix"]
    assert analyze_transcript(epm_tp).async_task_wakeup_cliff_count == 0


def test_step1_anomalies_dedup_cap_and_omission(tmp_path: Path) -> None:
    cfg = CostModelConfig()
    clean_tp = _write_jsonl(
        tmp_path / "conv-clean" / ".system_generated" / "logs" / "transcript_full.jsonl",
        [_turn(1, "10:00:00", "gemini-helium-high", 10_000, 5_000, 100, [])],
    )
    clean_bundle = agent_finops_audit.build_audit_bundle(
        files=[clean_tp],
        cost_cfg=cfg,
        scope={"reproduce_command": "audit clean"},
        db_path=None,
        tlr_dir=None,
    )
    assert clean_bundle["forensics_summary"]["anomalies"] == []
    assert "#### Anomalies" not in format_audit_markdown(clean_bundle)

    noisy_tp = _write_jsonl(
        tmp_path / "conv-noisy123" / ".system_generated" / "logs" / "transcript_full.jsonl",
        [
            _turn(
                1,
                "10:00:00",
                "custom-mystery-9",
                10_000,
                0,
                100,
                [_cmd("echo first")],
            ),
            _turn(
                2,
                "10:00:10",
                "custom-mystery-9",
                1_000,
                10_000,
                50,
                [_cmd("echo dup-model")],
            ),
            _turn(
                3,
                "10:00:20",
                "custom-mystery-9",
                30_000,
                0,
                100,
                [_cmd("echo cold-1")],
            ),
            {"step_index": 4, "type": "SYSTEM_MESSAGE", "content": "bg sender=x/task-7"},
            _turn(
                5,
                "10:00:30",
                "custom-mystery-9",
                31_000,
                0,
                100,
                [_cmd("echo wake-1")],
            ),
            _turn(
                6,
                "10:00:40",
                "custom-mystery-9",
                32_000,
                0,
                100,
                [_cmd("echo cold-2")],
            ),
        ],
    )
    noisy_bundle = agent_finops_audit.build_audit_bundle(
        files=[noisy_tp],
        cost_cfg=cfg,
        scope={"reproduce_command": "audit noisy"},
        db_path=None,
        tlr_dir=None,
    )
    anomalies = noisy_bundle["forensics_summary"]["anomalies"]
    assert len(anomalies) == 3
    assert [a["kind"] for a in anomalies] == [
        "unrecognized_model",
        "other_cold_miss",
        "other_cold_miss",
    ]
    assert [a["step_index"] for a in anomalies] == [1, 3, 6]
    md = format_audit_markdown(noisy_bundle)
    assert "#### Anomalies (Max 3)" in md
    anomaly_section = md.split("#### Anomalies (Max 3)", maxsplit=1)[1].split("#### ", maxsplit=1)[
        0
    ]
    bullets = [ln for ln in anomaly_section.splitlines() if ln.startswith("- ")]
    assert len(bullets) == 3
    assert (
        "`unrecognized_model` `conv-noi:S1` model=`custom-mystery-9` tools=`run_command`"
        in (bullets[0])
    )
    assert (
        "`other_cold_miss` `conv-noi:S3` model=`custom-mystery-9` tools=`run_command`"
        in (bullets[1])
    )
    assert (
        "`other_cold_miss` `conv-noi:S6` model=`custom-mystery-9` tools=`run_command`"
        in (bullets[2])
    )
    assert [a["kind"] for a in analyze_transcript_forensics(noisy_tp, cfg)["anomalies"]] == [
        "unrecognized_model",
        "other_cold_miss",
        "async_task_wakeup_cold_miss",
        "other_cold_miss",
    ]

    wake_tp = _write_jsonl(
        tmp_path / "conv-wake1234" / ".system_generated" / "logs" / "transcript_full.jsonl",
        [
            _turn(1, "10:00:00", "gemini-helium-high", 10_000, 0, 100, []),
            {"step_index": 2, "type": "SYSTEM_MESSAGE", "content": "bg sender=x/task-8"},
            _turn(3, "10:00:10", "gemini-helium-high", 30_000, 0, 100, [_cmd("echo wake")]),
        ],
    )
    wake_bundle = agent_finops_audit.build_audit_bundle(
        files=[wake_tp],
        cost_cfg=cfg,
        scope={"reproduce_command": "audit wake"},
        db_path=None,
        tlr_dir=None,
    )
    assert [a["kind"] for a in wake_bundle["forensics_summary"]["anomalies"]] == [
        "async_task_wakeup_cold_miss"
    ]
    assert (
        "`async_task_wakeup_cold_miss` `conv-wak:S3` model=`gemini-helium-high` tools=`run_command`"
        in format_audit_markdown(wake_bundle)
    )

    tp_b = _write_jsonl(
        tmp_path / "conv-bbbb" / ".system_generated" / "logs" / "transcript_full.jsonl",
        [_turn(1, "10:00:00", "custom-mystery-9", 10_000, 0, 100, [_cmd("echo b")])],
    )
    tp_a = _write_jsonl(
        tmp_path / "conv-aaaa" / ".system_generated" / "logs" / "transcript_full.jsonl",
        [_turn(2, "10:00:00", "custom-mystery-9", 10_000, 0, 100, [_cmd("echo a")])],
    )
    multi_bundle = agent_finops_audit.build_audit_bundle(
        files=[tp_b, tp_a],
        cost_cfg=cfg,
        scope={"reproduce_command": "audit multi"},
        db_path=None,
        tlr_dir=None,
    )
    assert [(a["conv_id"], a["model"]) for a in multi_bundle["forensics_summary"]["anomalies"]] == [
        ("conv-aaaa", "custom-mystery-9"),
        ("conv-bbbb", "custom-mystery-9"),
    ]


def test_parse_and_normalize_workspace_uris_and_worktree_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _parse_workspace_uris("") == []
    assert _parse_workspace_uris('["file:///work/ORCIA", "file:///work/other"]') == [
        "file:///work/ORCIA",
        "file:///work/other",
    ]
    assert _parse_workspace_uris("[invalid-json") == ["[invalid-json"]
    assert _parse_workspace_uris("file:///work/ORCIA") == ["file:///work/ORCIA"]
    assert _normalize_uri_path("") == ""
    assert _normalize_uri_path("file:///work/My%20Repo/") == "/work/My Repo"
    assert _normalize_uri_path("file:///") == "/"
    assert _normalize_uri_path("/work/ORCIA/") == "/work/ORCIA"

    repo_dir = tmp_path / "ORCIA"
    repo_dir.mkdir()
    monkeypatch.setattr(subprocess, "check_output", lambda *a, **kw: f"{repo_dir}\n")
    assert resolve_current_worktree_root(tmp_path) == repo_dir.resolve()

    def _boom(*_a: Any, **_kw: Any) -> str:
        raise subprocess.CalledProcessError(128, "git")

    monkeypatch.setattr(subprocess, "check_output", _boom)
    assert resolve_current_worktree_root(repo_dir) == repo_dir.resolve()


def test_resolve_project_by_worktree_exact_match_and_no_substring_collision(
    tmp_path: Path,
) -> None:
    db = _make_summaries_db(
        tmp_path / "conversation_summaries.db",
        [
            (
                "c1",
                "rag-1",
                "proj-rag",
                '["file:///alt/ORCIA-source-code-rag"]',
                5,
                "2026-12-20T01:00:00Z",
            ),
            (
                "c2",
                "rag-2",
                "proj-rag",
                "file:///alt/ORCIA-source-code-rag/",
                6,
                "2026-12-20T02:00:00Z",
            ),
            (
                "c3",
                "rag-3",
                "proj-rag",
                "file:///alt/ORCIA-source-code-rag",
                7,
                "2026-12-20T03:00:00Z",
            ),
            ("c4", "orcia-base", "proj-orcia-base", "file:///elsewhere/ORCIA/", 4, "2026-12-21"),
            (
                "c5",
                "orcia-exact-1",
                "proj-orcia-exact",
                '["file:///work/ORCIA"]',
                3,
                "2026-12-22T01:00:00Z",
            ),
            (
                "c6",
                "orcia-base-2",
                "proj-orcia-base",
                '["file:///elsewhere/ORCIA"]',
                3,
                "2026-12-22T02:00:00Z",
            ),
        ],
    )
    # Pass 1 exact path beats higher-count Pass 2 basename match.
    assert resolve_project_by_worktree(db, Path("/work/ORCIA")) == (
        "proj-orcia-exact",
        1,
        '["file:///work/ORCIA"]',
    )
    # Pass 2 exact basename matches ORCIA and never collides with ORCIA-source-code-rag.
    assert resolve_project_by_worktree(db, Path("/other/ORCIA")) == (
        "proj-orcia-base",
        2,
        "file:///elsewhere/ORCIA/",
    )
    # Exact basename works for sibling repo name too.
    assert resolve_project_by_worktree(db, Path("/other/ORCIA-source-code-rag")) == (
        "proj-rag",
        3,
        '["file:///alt/ORCIA-source-code-rag"]',
    )
    # Unmatched worktree returns None (no substring match).
    assert resolve_project_by_worktree(db, Path("/work/ORC")) is None


def test_exclude_active_conversation_and_cli_current_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    active = "11111111-1111-1111-1111-111111111111"
    sub = "22222222-2222-2222-2222-222222222222"
    target = "33333333-3333-3333-3333-333333333333"
    _write_jsonl(
        tdir / active / ".system_generated" / "logs" / "transcript_full.jsonl",
        [_turn(1, "10:00:00", "gemini-helium-high", 10_000, 0, 100, [])],
    )
    _write_jsonl(
        tdir / sub / ".system_generated" / "logs" / "transcript_full.jsonl",
        [
            {
                "step_index": 0,
                "type": "SYSTEM_MESSAGE",
                "content": f"sender={active} subagent start",
            },
            _turn(1, "10:01:00", "gemini-helium-high", 5_000, 0, 50, []),
        ],
    )
    _write_jsonl(
        tdir / target / ".system_generated" / "logs" / "transcript_full.jsonl",
        [_turn(1, "10:02:00", "gemini-helium-high", 12_000, 0, 120, [])],
    )

    filtered, excluded = exclude_active_conversation(
        [active, sub, target], active_conv_id=active, tdir=tdir
    )
    assert filtered == [target]
    assert excluded == active
    assert exclude_active_conversation([target], active_conv_id=None, tdir=tdir) == ([target], None)

    db = _make_summaries_db(
        tmp_path / "conversation_summaries.db",
        [
            (active, "audit", "proj-epic", '["file:///repo/ORCIA"]', 2, "2026-12-22T10:00:00Z"),
            (sub, "sub", "proj-epic", '["file:///repo/ORCIA"]', 2, "2026-12-22T10:01:00Z"),
            (target, "story-4", "proj-epic", '["file:///repo/ORCIA"]', 2, "2026-12-22T10:02:00Z"),
            ("other", "rag", "proj-rag", '["file:///repo/ORCIA-source-code-rag"]', 2, "2026-12-22"),
        ],
    )
    monkeypatch.setenv("ANTIGRAVITY_CONVERSATION_ID", active)
    monkeypatch.setattr(
        agent_finops_audit, "resolve_current_worktree_root", lambda: Path("/repo/ORCIA")
    )

    # Cap of 1 passes because active + subagent are excluded BEFORE --max-project-convs.
    out_json = tmp_path / "audit.json"
    rc = agent_finops_audit.main(
        [
            "--current-worktree",
            "--transcripts-dir",
            str(tdir),
            "--summaries-db",
            str(db),
            "--max-project-convs",
            "1",
            "--no-tlr",
            "--format",
            "json",
            "--output",
            str(out_json),
        ]
    )
    assert rc == 0
    bundle = json.loads(out_json.read_text(encoding="utf-8"))
    assert bundle["scope"]["project_id"] == "proj-epic"
    assert bundle["scope"]["excluded_active_conv_id"] == active
    assert bundle["telemetry"]["matched_conv_ids"] == [target]
    assert f"- **Excluded Active Conv:** `{active}`" in format_audit_markdown(bundle)

    # Unmatched worktree exits 2 and suggests --list-projects.
    monkeypatch.setattr(
        agent_finops_audit, "resolve_current_worktree_root", lambda: Path("/repo/MISSING")
    )
    rc_miss = agent_finops_audit.main(
        ["--current-worktree", "--transcripts-dir", str(tdir), "--summaries-db", str(db)]
    )
    assert rc_miss == 2
    assert "--list-projects" in capsys.readouterr().err


def test_list_projects_and_flag_conflicts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    tdir.mkdir()
    db = _make_summaries_db(
        tmp_path / "conversation_summaries.db",
        [
            ("a1", "t", "proj-b", '["file:///repo/b"]', 2, "2026-12-20T01:00:00Z"),
            ("a2", "t", "proj-a", "file:///repo/a", 2, "2026-12-21T01:00:00Z"),
            ("a3", "t", "proj-c", "file:///repo/c|alt", 2, "2026-12-19T01:00:00Z"),
            ("a4", "t", "proj-c", "file:///repo/c|alt", 2, "2026-12-22T01:00:00Z"),
        ],
    )
    projects = list_projects(db)
    assert [p["project_id"] for p in projects] == ["proj-c", "proj-a", "proj-b"]
    assert projects[0]["last_modified_time"] == "2026-12-22T01:00:00Z"
    assert "### Antigravity Projects (`3` total)" in format_projects_markdown(projects)
    assert "file:///repo/c/alt" in format_projects_markdown(projects)
    assert "No projects found" in format_projects_markdown([])

    out_md = tmp_path / "projects.md"
    assert (
        agent_finops_audit.main(
            [
                "--list-projects",
                "--transcripts-dir",
                str(tdir),
                "--summaries-db",
                str(db),
                "--format",
                "markdown",
                "--output",
                str(out_md),
            ]
        )
        == 0
    )
    assert "`proj-c` | 2 |" in out_md.read_text(encoding="utf-8")

    out_json = tmp_path / "projects.json"
    assert (
        agent_finops_audit.main(
            [
                "--list-projects",
                "--transcripts-dir",
                str(tdir),
                "--summaries-db",
                str(db),
                "--format",
                "json",
                "--output",
                str(out_json),
            ]
        )
        == 0
    )
    assert [p["project_id"] for p in json.loads(out_json.read_text(encoding="utf-8"))] == [
        "proj-c",
        "proj-a",
        "proj-b",
    ]

    # Missing DB -> exit 2.
    assert (
        agent_finops_audit.main(
            [
                "--list-projects",
                "--transcripts-dir",
                str(tdir),
                "--summaries-db",
                str(tmp_path / "missing.db"),
            ]
        )
        == 2
    )
    capsys.readouterr()

    for bad_args in (
        ["--current-worktree", "--project-id", "p1"],
        ["--current-worktree", "--project-name", "ORCIA"],
        ["--list-projects", "--current-worktree"],
        ["--list-projects", "--conv", "abc"],
        ["--list-projects", "--project-id", "p1"],
    ):
        assert agent_finops_audit.main(bad_args) == 2


def test_workflow_child_discovery_filters_and_active_exclusion(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fx = setup_workflow_fixture(tmp_path)
    monkeypatch.setenv("ANTIGRAVITY_CONVERSATION_ID", fx["self_active"])
    out_json = tmp_path / "wf.json"
    rc = agent_finops_audit.main(
        [
            "--conv",
            fx["root_id"],
            "--transcripts-dir",
            str(fx["tdir"]),
            "--summaries-db",
            str(fx["db"]),
            "--no-tlr",
            "--format",
            "json",
            "--output",
            str(out_json),
        ]
    )
    assert rc == 0
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["scope"]["workflow_children_discovered"] == 2
    assert payload["scope"]["workflow_child_conv_ids"] == [fx["self_1"], fx["self_2"]]
    assert set(payload["telemetry"]["matched_conv_ids"]) == {
        fx["root_id"],
        fx["self_1"],
        fx["self_2"],
        fx["research_1"],
    }
    assert payload["telemetry"]["conversations_matched"] == 4

    rc_md = agent_finops_audit.main(
        [
            "--conv",
            fx["root_id"],
            "--transcripts-dir",
            str(fx["tdir"]),
            "--summaries-db",
            str(fx["db"]),
            "--no-tlr",
            "--format",
            "markdown",
        ]
    )
    assert rc_md == 0
    assert "**Workflow Children:** `2`" in capsys.readouterr().out


def test_workflow_child_dedup_and_opt_out(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fx = setup_workflow_fixture(tmp_path)
    monkeypatch.setenv("ANTIGRAVITY_CONVERSATION_ID", fx["self_active"])

    dedup_json = tmp_path / "dedup.json"
    rc = agent_finops_audit.main(
        [
            "--conv",
            fx["root_id"],
            "--conv",
            fx["self_1"],
            "--transcripts-dir",
            str(fx["tdir"]),
            "--summaries-db",
            str(fx["db"]),
            "--no-tlr",
            "--format",
            "json",
            "--output",
            str(dedup_json),
        ]
    )
    assert rc == 0
    dedup = json.loads(dedup_json.read_text(encoding="utf-8"))
    assert dedup["scope"]["workflow_children_discovered"] == 1
    assert dedup["scope"]["workflow_child_conv_ids"] == [fx["self_2"]]
    assert dedup["telemetry"]["conversations_matched"] == 4

    opt_out_json = tmp_path / "opt_out.json"
    rc_off = agent_finops_audit.main(
        [
            "--conv",
            fx["root_id"],
            "--no-workflow-children",
            "--transcripts-dir",
            str(fx["tdir"]),
            "--summaries-db",
            str(fx["db"]),
            "--no-tlr",
            "--format",
            "json",
            "--output",
            str(opt_out_json),
        ]
    )
    assert rc_off == 0
    off = json.loads(opt_out_json.read_text(encoding="utf-8"))
    assert off["scope"]["workflow_children_discovered"] == 0
    assert off["scope"]["workflow_child_conv_ids"] == []
    assert off["telemetry"]["matched_conv_ids"] == [fx["root_id"]]


def test_extract_git_churn_git_commit_range_uses_numstat(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[list[str]] = []

    def fake_check_output(cmd: list[str], **_kw: object) -> str:
        calls.append(cmd)
        if cmd[:3] == ["git", "diff", "--numstat"]:
            return "120\t10\tapps/web/a.tsx\n30\t5\tapps/web/b.tsx\n-\t-\tapps/web/logo.png\n"
        return " 2 files changed, 15 insertions(+), 3 deletions(-)\n"

    monkeypatch.setattr(subprocess, "check_output", fake_check_output)

    range_via_commit = agent_finops_audit._extract_git_churn("d479d7a3..9b43550f", None)
    assert calls[-1] == ["git", "diff", "--numstat", "d479d7a3..9b43550f"]
    assert range_via_commit == {"files": 3, "insertions": 150, "deletions": 15, "total_churn": 165}

    range_via_flag = agent_finops_audit._extract_git_churn(None, "A..B")
    assert calls[-1] == ["git", "diff", "--numstat", "A..B"]
    assert range_via_flag == {"files": 3, "insertions": 150, "deletions": 15, "total_churn": 165}

    single_commit = agent_finops_audit._extract_git_churn("abc1234", None)
    assert calls[-1] == ["git", "show", "--shortstat", "--format=", "abc1234"]
    assert single_commit == {"files": 2, "insertions": 15, "deletions": 3, "total_churn": 18}

    tdir = tmp_path / "brain"
    _write_jsonl(
        tdir / "conv-rng" / ".system_generated" / "logs" / "transcript_full.jsonl",
        _sample_records(),
    )
    db = _make_summaries_db(
        tmp_path / "conversation_summaries.db",
        [("conv-rng", "Range Churn", "ws-1", "file:///repo/ORCIA", 10, "2026-12-22")],
    )
    rc = agent_finops_audit.main(
        [
            "--conv",
            "conv-rng",
            "--transcripts-dir",
            str(tdir),
            "--summaries-db",
            str(db),
            "--git-commit",
            "d479d7a3..9b43550f",
            "--no-tlr",
            "--format",
            "markdown",
        ]
    )
    assert rc == 0
    md = capsys.readouterr().out
    assert "`3` files (`+150/-15`, `165` LOC)" in md
