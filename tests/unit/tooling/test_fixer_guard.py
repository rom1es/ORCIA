"""Unit tests for stateful fixer-guard CLI and deterministic gate integration (`REQ-11`)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from scripts.agent_check import main as cli_main
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.fixer_guard import (
    MAX_CONSECUTIVE_FAILURES,
    MAX_FIXER_CALLS,
    evaluate_fixer_guard_state,
)
from scripts.agent_check_lib.fixer_guard import main as fixer_guard_main
from scripts.agent_check_lib.gate_runner import run_deterministic_gates
from scripts.agent_check_lib.runner_exec import CommandResult


def _make_gate_repo(tmp_path: Path) -> tuple[Path, ToolchainEnv]:
    repo = tmp_path / "repo"
    (repo / ".venv" / "bin").mkdir(parents=True)
    for name in ("ruff", "mypy", "lint-imports"):
        (repo / ".venv" / "bin" / name).write_text("#!/bin/sh\n", encoding="utf-8")
    for rel in (
        "scripts/lint_tests.py",
        "tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py",
        "tests/unit/test_integration_no_manual_app_state_audit.py",
    ):
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# placeholder\n", encoding="utf-8")
    env_info = ToolchainEnv(
        repo_root=repo,
        venv_dir=repo / ".venv",
        python_bin=Path(sys.executable),
        ruff_bin=repo / ".venv" / "bin" / "ruff",
        mypy_bin=repo / ".venv" / "bin" / "mypy",
        lint_imports_bin=repo / ".venv" / "bin" / "lint-imports",
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(repo),
    )
    return repo, env_info


def _load_state(repo: Path, safe_story_id: str) -> dict[str, Any]:
    path = repo / ".agent_check" / "state" / f"{safe_story_id}.json"
    return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def _fg(root: Path, story: str, *flags: str) -> int:
    return fixer_guard_main(["--root", str(root), "--story", story, *flags])


def test_fixer_guard_check_boundaries_for_calls_and_consecutive_failures(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    story = "orc-03-bounds"
    assert _fg(tmp_path, story, "--check") == 0
    init_out = json.loads(capsys.readouterr().out)
    assert init_out["fixer_calls"] == 0
    assert init_out["consecutive_failures"] == 0
    assert init_out["max_fixer_calls"] == MAX_FIXER_CALLS == 3
    assert init_out["max_consecutive_failures"] == MAX_CONSECUTIVE_FAILURES == 2
    assert init_out["cap_breached"] is False
    assert init_out["status"] == "OK"

    # At boundary: 2 calls and 1 failure -> still allowed (exit 0).
    assert _fg(tmp_path, story, "--record-dispatch") == 0
    assert _fg(tmp_path, story, "--record-dispatch") == 0
    assert _fg(tmp_path, story, "--record-outcome", "--failure") == 0
    capsys.readouterr()
    assert _fg(tmp_path, story, "--check") == 0
    capsys.readouterr()

    # 3rd dispatch hits MAX_FIXER_CALLS == 3 -> exit 2 + HALT_OPERATOR_REQUIRED.
    assert _fg(tmp_path, story, "--record-dispatch") == 0
    capsys.readouterr()
    assert _fg(tmp_path, story, "--check") == 2
    err = capsys.readouterr().err
    assert "HALT_OPERATOR_REQUIRED" in err
    assert "fixer_calls=3/3" in err

    # Separate story hitting consecutive_failures == 2 with only 1 fixer call -> exit 2.
    story_fail = "orc-03-fail-cap"
    assert _fg(tmp_path, story_fail, "--record-dispatch") == 0
    assert _fg(tmp_path, story_fail, "--record-outcome", "--failure") == 0
    assert _fg(tmp_path, story_fail, "--record-outcome", "--failure") == 0
    capsys.readouterr()
    assert _fg(tmp_path, story_fail, "--check") == 2
    fail_err = capsys.readouterr().err
    assert "HALT_OPERATOR_REQUIRED" in fail_err
    assert "consecutive_failures=2/2" in fail_err


def test_fixer_guard_dispatch_and_outcome_never_double_count_and_sanitize_id(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    story = "epic/orc-03"
    safe_story = "epic_orc-03"

    assert _fg(tmp_path, story, "--record-dispatch", "--reason", "lot-2a") == 0
    state = _load_state(tmp_path, safe_story)
    assert state["schema_version"] == 1
    assert state["story_id"] == safe_story
    assert state["fixer_calls"] == 1
    assert state["consecutive_failures"] == 0

    assert _fg(tmp_path, story, "--record-outcome", "--failure", "--reason", "mypy-fail") == 0
    state = _load_state(tmp_path, safe_story)
    assert state["fixer_calls"] == 1
    assert state["consecutive_failures"] == 1

    assert _fg(tmp_path, story, "--record-dispatch") == 0
    assert _fg(tmp_path, story, "--record-outcome", "--success") == 0
    capsys.readouterr()
    state = _load_state(tmp_path, safe_story)
    assert state["fixer_calls"] == 2
    assert state["consecutive_failures"] == 0
    assert [entry["action"] for entry in state["entries"]] == [
        "dispatch",
        "outcome_failure",
        "dispatch",
        "outcome_success",
    ]
    assert all(entry["timestamp_utc"].endswith("Z") for entry in state["entries"])

    for bad_story in ("", "...", "..", "."):
        assert _fg(tmp_path, bad_story, "--check") == 2
        capsys.readouterr()

    for bad_flags in (
        ("--record-outcome",),
        ("--record-outcome", "--success", "--failure"),
        ("--check", "--success"),
    ):
        with pytest.raises(SystemExit) as exc:
            _fg(tmp_path, story, *bad_flags)
        assert exc.value.code == 2


def test_fixer_guard_reset_requires_operator_ack_and_preserves_history(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    story = "orc-03-reset"
    for _ in range(3):
        assert _fg(tmp_path, story, "--record-dispatch") == 0
    assert _fg(tmp_path, story, "--record-outcome", "--failure") == 0
    capsys.readouterr()

    assert _fg(tmp_path, story, "--reset") == 2
    assert "--operator-ack" in capsys.readouterr().err
    pre_reset = evaluate_fixer_guard_state(tmp_path, story)
    assert pre_reset["fixer_calls"] == 3
    assert pre_reset["consecutive_failures"] == 1

    assert _fg(tmp_path, story, "--reset", "--operator-ack", "--reason", "human-ack") == 0
    capsys.readouterr()
    assert _fg(tmp_path, story, "--check") == 0
    capsys.readouterr()

    state = _load_state(tmp_path, story)
    assert state["fixer_calls"] == 0
    assert state["consecutive_failures"] == 0
    assert state["entries"][-1]["action"] == "reset"
    assert state["entries"][-1]["reason"] == "human-ack"
    assert len(state["entries"]) == 5


def test_agent_check_fixer_guard_cli_and_gate_runner_enforcement(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as help_exc:
        cli_main(["fixer-guard", "--help"])
    assert help_exc.value.code == 0
    help_out = capsys.readouterr().out
    assert "--record-dispatch" in help_out
    assert "--operator-ack" in help_out

    repo, env_info = _make_gate_repo(tmp_path)
    story = "orc-03-gate"
    assert cli_main(["fixer-guard", "--root", str(repo), "--story", story, "--check"]) == 0
    capsys.readouterr()

    ok_verdict = run_deterministic_gates(
        env_info,
        profile="post-worker",
        touched_files=[],
        verdict_path=tmp_path / "verdict_ok.json",
        story_id=story,
        runner=lambda *_a: CommandResult(0, "ok", ""),
    )
    assert ok_verdict.passed is True
    assert ok_verdict.fixer_guard is not None
    assert ok_verdict.fixer_guard["cap_breached"] is False

    for _ in range(3):
        assert (
            cli_main(["fixer-guard", "--root", str(repo), "--story", story, "--record-dispatch"])
            == 0
        )
    capsys.readouterr()

    # pre-merge does not enforce fixer_guard
    pre_verdict = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        touched_files=[],
        verdict_path=tmp_path / "verdict_pre.json",
        story_id=story,
        skip_docs_site=True,
        runner=lambda *_a: CommandResult(0, "ok", ""),
    )
    assert pre_verdict.passed is True
    assert pre_verdict.fixer_guard is None

    monkeypatch.setattr("scripts.agent_check.resolve_toolchain_env", lambda _r: env_info)
    monkeypatch.setattr("scripts.agent_check.normalize_file_args", lambda _r, _f: [])
    monkeypatch.setattr(
        "scripts.agent_check_lib.gate_runner._run_subprocess_with_timeout",
        lambda *_a: CommandResult(0, "ok", ""),
    )
    cli_verdict_path = tmp_path / "verdict_cli.json"
    rc = cli_main(
        [
            "gate",
            "--profile",
            "post-worker",
            "--story-id",
            story,
            "--verdict-out",
            str(cli_verdict_path),
        ]
    )
    assert rc == 1
    cli_payload = json.loads(cli_verdict_path.read_text(encoding="utf-8"))
    assert cli_payload["passed"] is False
    assert cli_payload["failure_reason"] == "HALT_OPERATOR_REQUIRED: fixer guard cap breached"
    assert cli_payload["fixer_guard"]["cap_breached"] is True
    assert cli_payload["fixer_guard"]["status"] == "HALT_OPERATOR_REQUIRED"


def test_post_fixer_gate_allows_third_passing_call_and_blocks_breaches(tmp_path: Path) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    story, ok = "orc-03-post-fixer", lambda *_a: CommandResult(0, "ok", "")
    for _ in range(3):
        assert _fg(repo, story, "--record-dispatch") == 0

    def _run(tag: str, sid: str, runner: Any = ok) -> Any:
        return run_deterministic_gates(
            env_info,
            profile="post-fixer",
            touched_files=[],
            verdict_path=tmp_path / f"{tag}.json",
            story_id=sid,
            runner=runner,
        )

    pass_verdict = _run("pass", story)
    assert pass_verdict.passed is True
    assert pass_verdict.failure_reason is None
    assert pass_verdict.fixer_guard is not None and pass_verdict.fixer_guard["cap_breached"] is True

    fail_check = _run("fail_check", story, lambda *_a: CommandResult(1, "", "lint failed"))
    assert fail_check.passed is False
    assert fail_check.failure_reason == "HALT_OPERATOR_REQUIRED: fixer guard cap breached"

    assert _fg(repo, story, "--record-outcome", "--failure") == 0
    assert _fg(repo, story, "--record-outcome", "--failure") == 0
    fail_streak = _run("fail_streak", story)
    assert fail_streak.passed is False
    assert fail_streak.failure_reason == "HALT_OPERATOR_REQUIRED: fixer guard cap breached"

    for _ in range(4):
        assert _fg(repo, "orc-03-post-fixer-4", "--record-dispatch") == 0
    over_cap = _run("over_cap", "orc-03-post-fixer-4")
    assert over_cap.passed is False
    assert over_cap.failure_reason == "HALT_OPERATOR_REQUIRED: fixer guard cap breached"


def test_gate_runner_fails_closed_on_corrupt_state_or_invalid_story_id(tmp_path: Path) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    state_dir = repo / ".agent_check" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "corrupt-story.json").write_text("{not-json", encoding="utf-8")

    for profile, sid in [("post-worker", "corrupt-story"), ("post-fixer", "..")]:
        verdict = run_deterministic_gates(
            env_info,
            profile=profile,
            touched_files=[],
            verdict_path=tmp_path / f"v_{profile}.json",
            story_id=sid,
            runner=lambda *_a: CommandResult(0, "ok", ""),
        )
        assert verdict.passed is False
        assert verdict.failure_reason is not None
        assert "Invalid fixer-guard state" in verdict.failure_reason
        assert verdict.fixer_guard is not None
        assert verdict.fixer_guard["cap_breached"] is True
        assert verdict.fixer_guard["status"] == "INVALID_STATE"
