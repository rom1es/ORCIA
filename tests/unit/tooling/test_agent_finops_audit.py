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
from scripts.agent_check_lib.token_parser import analyze_transcript
from scripts.agent_token_report import CostModelConfig, aggregate_reports

from scripts import agent_finops_audit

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
