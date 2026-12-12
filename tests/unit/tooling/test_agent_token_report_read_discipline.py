"""Unit tests for Axis 1 telemetry read-duplication parsing and KPIs (`T-D9`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from scripts.agent_check_lib.token_kpi import coerce_line_int, unwrap_json_str
from scripts.agent_check_lib.token_parser import _read_path_and_range, analyze_transcript
from scripts.agent_token_report import main as report_main


def _write_jsonl(path: Path, records: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


def _planner(
    calls: list[dict[str, object]],
    *,
    fresh: int = 100,
    cached: int = 200,
    out: int = 25,
) -> dict[str, object]:
    return {
        "type": "PLANNER_RESPONSE",
        "model": "gemini-4-hydrogen-high",
        "input_tokens": fresh,
        "cache_read_tokens": cached,
        "output_tokens": out,
        "tool_calls": calls,
    }


@pytest.mark.parametrize(
    ("raw_val", "expected"),
    [
        (None, ""),
        ("  /abs/path/file.py  ", "/abs/path/file.py"),
        ('"/abs/path/file.py"', "/abs/path/file.py"),
        ('"C:\\\\repo\\\\file.py"', "C:\\repo\\file.py"),
        ('"unclosed', '"unclosed'),
    ],
)
def test_unwrap_json_str_handles_plain_and_json_quoted_values(
    raw_val: object, expected: str
) -> None:
    assert unwrap_json_str(raw_val) == expected


@pytest.mark.parametrize(
    ("raw_bound", "expected"),
    [
        (None, None),
        (True, None),
        (False, None),
        (1, 1),
        (150, 150),
        ("1", 1),
        ("150", 150),
        ('"1"', 1),
        ('"150"', 150),
        ("null", None),
        ("abc", None),
        ("", None),
    ],
)
def test_coerce_line_int_handles_ints_strings_and_invalid_bounds(
    raw_bound: object, expected: int | None
) -> None:
    assert coerce_line_int(raw_bound) == expected


def test_read_path_and_range_unwraps_json_quoted_path_and_string_bounds() -> None:
    path, start, end = _read_path_and_range(
        {"Path": '"/repo/apps/api/main.py"', "StartLine": '"1"', "EndLine": "150"}
    )
    assert path == "/repo/apps/api/main.py"
    assert start == 1
    assert end == 150


@pytest.mark.parametrize(
    ("second_start", "second_end", "expected_dupes", "expected_rate"),
    [
        ("151", "300", 0, 0.0),
        ("150", "239", 1, 0.5),
    ],
)
def test_token_parser_disjoint_vs_overlapping_pagination_with_json_quoted_args(
    tmp_path: Path,
    second_start: str,
    second_end: str,
    expected_dupes: int,
    expected_rate: float,
) -> None:
    tdir = tmp_path / "brain"
    conv_id = "aaaa1111-1111-1111-1111-111111111111"
    _write_jsonl(
        tdir / conv_id / "transcript.jsonl",
        [
            _planner(
                [
                    {
                        "name": "read_file",
                        "arguments": {
                            "Path": '"/repo/scripts/scout_pack.py"',
                            "StartLine": "1",
                            "EndLine": "150",
                        },
                    },
                    {
                        "name": "read_file",
                        "arguments": {
                            "Path": '"/repo/scripts/scout_pack.py"',
                            "StartLine": second_start,
                            "EndLine": second_end,
                        },
                    },
                ]
            )
        ],
    )
    stats = analyze_transcript(tdir / conv_id / "transcript.jsonl")
    assert stats.total_read_file_calls == 2
    assert stats.duplicate_read_file_calls == expected_dupes
    assert pytest.approx(expected_rate, abs=1e-4) == (
        stats.duplicate_read_file_calls / stats.total_read_file_calls
    )


@pytest.mark.parametrize(
    ("raw_path", "expect_gen", "expect_r02"),
    [
        ("openapi.json", 1, 1),
        ('"/repo/openapi.json"', 1, 1),
        ("pnpm-lock.yaml", 1, 1),
        ('"/repo/pnpm-lock.yaml"', 1, 1),
        ("uv.lock", 1, 1),
        ('"/repo/uv.lock"', 1, 1),
        ("docs/product/capabilities.yaml", 0, 1),
        ('"/repo/docs/product/capabilities.yaml"', 0, 1),
        ("docs/architecture/architecture.md", 0, 1),
        ('"/repo/docs/testing-strategy.md"', 0, 1),
        ('"/repo/docs/implementation-artifacts/tech-lead-reports/README.md"', 0, 1),
        ('"/repo/packages/api-client/src/generated/index.ts"', 1, 1),
    ],
)
def test_token_parser_dollar_anchored_r_read_02_and_generated_paths_quoted_and_unquoted(
    tmp_path: Path, raw_path: str, expect_gen: int, expect_r02: int
) -> None:
    path = tmp_path / "conv" / "transcript.jsonl"
    _write_jsonl(path, [_planner([{"name": "read_file", "arguments": {"Path": raw_path}}])])
    stats = analyze_transcript(path)
    assert stats.generated_full_read_count == expect_gen
    assert stats.r_read_02_full_read_count == expect_r02

    _write_jsonl(
        path,
        [
            _planner(
                [
                    {
                        "name": "read_file",
                        "arguments": {"Path": raw_path, "StartLine": "1", "EndLine": "50"},
                    }
                ]
            )
        ],
    )
    bounded = analyze_transcript(path)
    assert bounded.generated_full_read_count == 0
    assert bounded.r_read_02_full_read_count == 0


@pytest.mark.parametrize(
    ("write_tool", "path_key"),
    [
        ("edit_file", "Path"),
        ("write_file", "Path"),
        ("replace_file_content", "TargetFile"),
        ("multi_replace_file_content", "TargetFile"),
        ("write_to_file", "TargetFile"),
    ],
)
def test_token_parser_write_tools_separate_post_edit_rereads_from_duplicates(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], write_tool: str, path_key: str
) -> None:
    tdir = tmp_path / "brain"
    conv_id = "bbbb2222-2222-2222-2222-222222222222"
    target = "/repo/packages/orcia-core/src/mod.py"
    quoted_target = f'"{target}"'
    _write_jsonl(
        tdir / conv_id / "transcript.jsonl",
        [
            _planner(
                [
                    {
                        "name": "read_file",
                        "arguments": {"Path": target, "StartLine": 1, "EndLine": 100},
                    },
                    {"name": write_tool, "arguments": {path_key: quoted_target}},
                    {
                        "name": "read_file",
                        "arguments": {"Path": quoted_target, "StartLine": "1", "EndLine": "100"},
                    },
                ]
            ),
            _planner(
                [
                    {
                        "name": "read_file",
                        "arguments": {"Path": target, "StartLine": 1, "EndLine": 100},
                    }
                ]
            ),
        ],
    )
    stats = analyze_transcript(tdir / conv_id / "transcript.jsonl")
    assert stats.total_read_file_calls == 3
    assert stats.post_edit_reread_count == 1
    assert stats.duplicate_read_file_calls == 1

    rc = report_main(["--transcripts-dir", str(tdir), "--conv", conv_id, "--format", "json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["post_edit_reread_count"] == 1
    assert payload["duplicate_read_file_calls"] == 1
    assert payload["duplicate_read_rate"] == pytest.approx(1 / 3, abs=1e-4)


def test_token_report_aggregates_cross_conversation_reread_kpis(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tdir = tmp_path / "brain"
    plan_id = "1111aaaa-1111-1111-1111-111111111111"
    exec_id = "2222bbbb-2222-2222-2222-222222222222"
    worker_id = "3333cccc-3333-3333-3333-333333333333"

    _write_jsonl(
        tdir / plan_id / "transcript.jsonl",
        [
            _planner(
                [
                    {"name": "read_file", "arguments": {"Path": "/repo/a.py"}},
                    {"name": "read_file", "arguments": {"Path": '"/repo/b.py"'}},
                ]
            )
        ],
    )
    _write_jsonl(
        tdir / exec_id / "transcript.jsonl",
        [
            _planner(
                [
                    {"name": "read_file", "arguments": {"Path": "/repo/a.py"}},
                    {"name": "read_file", "arguments": {"Path": "/repo/c.py"}},
                ]
            )
        ],
    )
    _write_jsonl(
        tdir / worker_id / "transcript.jsonl",
        [
            {"type": "SYSTEM_MESSAGE", "step_index": 0, "content": f"sender={exec_id}"},
            _planner(
                [
                    {
                        "name": "read_file",
                        "arguments": {"Path": "/repo/a.py", "StartLine": "1", "EndLine": "50"},
                    },
                    {
                        "name": "read_file",
                        "arguments": {"Path": "/repo/a.py", "StartLine": "1", "EndLine": "50"},
                    },
                    {"name": "read_file", "arguments": {"Path": "/repo/b.py"}},
                ]
            ),
        ],
    )

    rc = report_main(
        ["--transcripts-dir", str(tdir), "--conv", f"{plan_id},{exec_id}", "--format", "json"]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["conversations_matched"] == 3
    assert payload["cross_conversation_reread_count"] == 3
    assert payload["cross_conversation_reread_files"] == 2
    assert payload["duplicate_read_file_calls"] == 1
    assert payload["post_edit_reread_count"] == 0

    rc_md = report_main(
        ["--transcripts-dir", str(tdir), "--conv", f"{plan_id},{exec_id}", "--format", "markdown"]
    )
    assert rc_md == 0
    md = capsys.readouterr().out
    assert "post-edit re-reads `0`, cross-conv re-reads `3` (`2` files)" in md

    rc_single = report_main(["--transcripts-dir", str(tdir), "--conv", plan_id, "--format", "json"])
    assert rc_single == 0
    single_payload = json.loads(capsys.readouterr().out)
    assert single_payload["cross_conversation_reread_count"] == 0
    assert single_payload["cross_conversation_reread_files"] == 0
