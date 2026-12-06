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
from scripts.agent_token_report import CostModelConfig, classify_model_tier
from scripts.agent_token_report import main as report_main
from scripts.tlr_generator_lib import load_optional_json


def _write_jsonl(path: Path, records: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


def _planner(model: str, fresh: int = 100, cached: int = 200, out: int = 25) -> dict[str, object]:
    return {
        "type": "PLANNER_RESPONSE",
        "model": model,
        "input_tokens": fresh,
        "cache_read_tokens": cached,
        "output_tokens": out,
    }


def test_token_report_skip_writes_stderr_only_and_never_corrupts_output_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    out_file = tmp_path / ".agent_check" / "token_report.json"

    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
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
        ["--transcripts-dir", str(tdir), "--format", "json", "--output", str(out_file)]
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
    fallback_cfg = CostModelConfig(
        catalog_entries=load_model_catalog_entries(tmp_path / "missing-catalog.toml")
    )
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
        ("gemini-4-hydrogen-tiered-xhigh", "quick"),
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
        ("local/claude-opus-4-6", "unknown"),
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
    assert report_main(["--transcripts-dir", str(tdir), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["unrecognized_models"] == ["my-private-model-v1"]
    assert data["model_breakdown"]["my-private-model-v1"]["tier"] == "unknown"
    assert data["weighted_cost_by_tier"]["unknown"] == pytest.approx(200.0)
    assert data["weighted_cost_by_tier"]["deep"] == pytest.approx(600.0)

    assert report_main(["--transcripts-dir", str(tdir), "--format", "markdown"]) == 0
    md = capsys.readouterr().out
    expected_warn = (
        "Unrecognized Models (`unknown` tier, `1.0x` default weight): `my-private-model-v1`"
    )
    assert expected_warn in md
    assert "| `my-private-model-v1` | `unknown` |" in md


def _planner_with_cmd(
    model: str, fresh: int, cached: int, tool_name: str, cmd: str, *, key: str = "CommandLine"
) -> dict[str, object]:
    return {
        "type": "PLANNER_RESPONSE",
        "model": model,
        "input_tokens": fresh,
        "cache_read_tokens": cached,
        "output_tokens": 50,
        "tool_calls": [{"name": tool_name, "arguments": {key: cmd}}],
    }


def test_kv_cache_cliff_and_shell_hygiene_telemetry_in_json_and_markdown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    _write_jsonl(
        tdir / "conv-hygiene" / "transcript.jsonl",
        [
            # Turn 1 cold start (>= 50k fresh, 0% cached): MUST NOT count as cliff
            _planner("gemini-4-neon-high", fresh=80_000, cached=0, out=100),
            # Turn 2 warm enough (hit rate == 0.20 exactly): MUST NOT count as cliff
            _planner("gemini-4-neon-high", fresh=50_000, cached=12_500, out=100),
            # Turn 3 fresh < 50_000: MUST NOT count as cliff
            _planner("gemini-4-neon-high", fresh=49_999, cached=0, out=100),
            # Turn 4 cliff (fresh >= 50_000, hit rate < 0.20) + && chain + raw grep
            _planner_with_cmd(
                "gemini-4-neon-high", 60_000, 5_000, "run_command", "pytest -q && ruff check"
            ),
            # Turn 5 cliff + raw grep -rn and chained ; rg
            _planner_with_cmd("gemini-4-neon-high", 50_000, 0, "bash", "grep -rn foo scripts/"),
            _planner_with_cmd("gemini-4-neon-high", 1_000, 5_000, "shell", "echo ok; rg bar app/"),
            _planner_with_cmd(
                "gemini-4-neon-high", 1_000, 5_000, "bash", "egrep -n pat x.py", key="command"
            ),
            _planner_with_cmd(
                "gemini-4-neon-high", 1_000, 5_000, "bash", "fgrep -n pat x.py", key="command"
            ),
            _planner_with_cmd(
                "gemini-4-neon-high", 1_000, 5_000, "run_command", "echo ok && grep foo bar"
            ),
            # Negative shell hygiene cases: agent_search.py and piped grep must NOT trigger
            _planner_with_cmd(
                "gemini-4-neon-high",
                1_000,
                5_000,
                "run_command",
                ".venv/bin/python scripts/agent_search.py pattern",
            ),
            _planner_with_cmd(
                "gemini-4-neon-high", 1_000, 5_000, "run_command", "pytest -q | grep FAILED"
            ),
        ],
    )

    assert report_main(["--transcripts-dir", str(tdir), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["kv_cache_cliff_count"] == 2
    assert data["shell_and_chain_count"] == 2
    assert data["raw_grep_or_rg_count"] == 5

    assert report_main(["--transcripts-dir", str(tdir), "--format", "markdown"]) == 0
    md = capsys.readouterr().out
    assert "- Session Hygiene: KV-Cache cliffs `2`, `&&` chains `2`, raw `grep`/`rg` `5`" in md
