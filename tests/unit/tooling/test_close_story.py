"""Unit tests for `scripts/agent_check_lib/close_story.py` (`REQ-01`, `REQ-02`, `INV-4`)."""

from __future__ import annotations

from pathlib import Path

import pytest
from scripts.agent_check import main as agent_check_main
from scripts.agent_check_lib.close_story import main as close_story_main
from scripts.agent_check_lib.close_story import run_close_story
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.runner_exec import CommandResult


def _seed_close_repo(
    tmp_path: Path,
    *,
    status: str = "built",
    baseline_revision: str = "abc1234def5678",  # pragma: allowlist secret
    with_mutmut: bool = False,
) -> tuple[Path, Path, ToolchainEnv]:
    repo = tmp_path / "repo"
    (repo / ".venv" / "bin").mkdir(parents=True)
    for name in ("python", "ruff", "mypy", "lint-imports"):
        (repo / ".venv" / "bin" / name).write_text("#!/bin/sh\n", encoding="utf-8")
    plan_dir = repo / "docs" / "implementation-artifacts" / "bmad" / "epic-test" / "tickets"
    plan_dir.mkdir(parents=True)
    plan_path = plan_dir / "story-1-sample-plan.md"
    plan_path.write_text(
        f"---\ntitle: 'Sample Story'\nticket: '1'\nstatus: {status}\n"
        f"baseline_revision: '{baseline_revision}'\n---\n\n# Plan\n",
        encoding="utf-8",
    )
    if with_mutmut:
        tmp_dir = repo / ".agent_check" / "tmp"
        tmp_dir.mkdir(parents=True)
        (tmp_dir / "mutmut-results-1.json").write_text('{"results": []}\n', encoding="utf-8")
    env_info = ToolchainEnv(
        repo_root=repo,
        venv_dir=repo / ".venv",
        python_bin=repo / ".venv" / "bin" / "python",
        ruff_bin=repo / ".venv" / "bin" / "ruff",
        mypy_bin=repo / ".venv" / "bin" / "mypy",
        lint_imports_bin=repo / ".venv" / "bin" / "lint-imports",
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(repo),
    )
    return repo, plan_path, env_info


@pytest.mark.parametrize("status", ["built", "done"])
def test_close_story_runs_steps_1_through_8_in_order(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    status: str,
) -> None:
    repo, plan_path, env_info = _seed_close_repo(tmp_path, status=status, with_mutmut=True)
    recorded: list[tuple[list[str], Path]] = []

    def _fake_runner(cmd: list[str], cwd: Path, _env: dict[str, str]) -> CommandResult:
        recorded.append((cmd, cwd))
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    monkeypatch.setattr("scripts.agent_check_lib.close_story._default_runner", _fake_runner)
    monkeypatch.setattr(
        "scripts.agent_check_lib.close_story.resolve_toolchain_env", lambda _r: env_info
    )

    rc = agent_check_main(
        [
            "close-story",
            "--root",
            str(repo),
            "--plan",
            str(plan_path),
            "--story",
            "1",
            "--domain",
            "Governance (feature)",
            "--conv",
            "conv-uuid-123",
            "--transcripts-dir",
            str(tmp_path / "brain"),
            "--date",
            "2026-12-11",
        ]
    )
    assert rc == 0
    assert "PASS [close-story]: 8/8 steps completed for 1" in capsys.readouterr().out
    assert len(recorded) == 8
    assert all(cwd == repo.resolve() for _, cwd in recorded)

    cmds = [cmd for cmd, _ in recorded]
    assert cmds[0][1:] == [
        "scripts/agent_check.py",
        "full",
        "--base-rev",
        "abc1234def5678",  # pragma: allowlist secret
        "--skip-docs-site",
    ]
    assert cmds[1][1:] == [
        "scripts/agent_check.py",
        "gate",
        "--profile",
        "pre-merge",
        "--base-rev",
        "abc1234def5678",  # pragma: allowlist secret
        "--skip-docs-site",
    ]
    assert cmds[2][1:] == ["scripts/agent_check.py", "budget"]
    assert cmds[3][1:] == [
        "scripts/agent_token_report.py",
        "--transcripts-dir",
        str(tmp_path / "brain"),
        "--conv",
        "conv-uuid-123",
        "--format",
        "json",
        "--output",
        ".agent_check/token_report.json",
    ]
    assert cmds[4][1:3] == ["scripts/generate_story_tlr.py", "--repo-root"]
    assert "--story" in cmds[4] and "1" in cmds[4]
    assert "--domain" in cmds[4] and "Governance (feature)" in cmds[4]
    assert "--date" in cmds[4] and "2026-12-11" in cmds[4]
    assert "--mutmut-results" in cmds[4]
    assert cmds[4][-1] == "--sync-index"
    assert cmds[5] == ["pnpm", "site:sync"]
    assert cmds[6][1:] == ["scripts/check_implementation_docs.py"]
    assert cmds[7] == ["pnpm", "site:check"]


def test_close_story_fails_fast_on_step_error(tmp_path: Path) -> None:
    repo, plan_path, env_info = _seed_close_repo(tmp_path, status="built")
    executed: list[list[str]] = []

    def _failing_runner(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        if len(executed) == 3:
            return CommandResult(returncode=2, stdout="", stderr="budget exceeded\n")
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        env_info=env_info,
        runner=_failing_runner,
    )
    assert res.passed is False
    assert res.steps_executed == 3
    assert res.failed_step == "budget"
    assert res.returncode == 2
    assert "step 3/8 (budget)" in res.message
    assert len(executed) == 3


@pytest.mark.parametrize(
    ("mutation", "expected_err"),
    [
        ("missing_plan", "Missing plan file"),
        ("in_progress", "Plan status must be 'built' or 'done'"),
        ("empty_rev", "Missing, empty, or NO_VCS baseline_revision"),
        ("no_vcs", "Missing, empty, or NO_VCS baseline_revision"),
    ],
)
def test_close_story_aborts_before_running_any_step_on_bad_preconditions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    mutation: str,
    expected_err: str,
) -> None:
    status = "in-progress" if mutation == "in_progress" else "built"
    rev = "" if mutation == "empty_rev" else ("NO_VCS" if mutation == "no_vcs" else "abc1234")
    repo, plan_path, env_info = _seed_close_repo(tmp_path, status=status, baseline_revision=rev)
    if mutation == "missing_plan":
        plan_path = repo / "docs" / "missing-plan.md"

    called: list[list[str]] = []

    def _boom_runner(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        called.append(cmd)
        return CommandResult(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("scripts.agent_check_lib.close_story._default_runner", _boom_runner)
    monkeypatch.setattr(
        "scripts.agent_check_lib.close_story.resolve_toolchain_env", lambda _r: env_info
    )

    rc = close_story_main(["--root", str(repo), "--plan", str(plan_path)])
    assert rc == 1
    assert called == []
    err = capsys.readouterr().err
    assert "FAIL [close-story]:" in err
    assert expected_err in err


@pytest.mark.parametrize(
    ("conv_flags", "expected_token_tail"),
    [
        (
            ["--conv", "conv-plan", "--conv", "conv-exec"],
            ["--conv", "conv-plan", "--conv", "conv-exec"],
        ),
        (
            ["--conv", "conv-plan, conv-exec", "--conv", "conv-exec,conv-extra"],
            ["--conv", "conv-plan", "--conv", "conv-exec", "--conv", "conv-extra"],
        ),
        (["--conv", " , "], ["--story", "1"]),
    ],
)
def test_close_story_forwards_repeated_and_comma_conv_ids(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    conv_flags: list[str],
    expected_token_tail: list[str],
) -> None:
    repo, plan_path, env_info = _seed_close_repo(tmp_path, status="built")
    recorded: list[list[str]] = []

    def _fake_runner(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        recorded.append(cmd)
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    monkeypatch.setattr("scripts.agent_check_lib.close_story._default_runner", _fake_runner)
    monkeypatch.setattr(
        "scripts.agent_check_lib.close_story.resolve_toolchain_env", lambda _r: env_info
    )

    rc = agent_check_main(
        [
            "close-story",
            "--root",
            str(repo),
            "--plan",
            str(plan_path),
            "--story",
            "1",
            "--transcripts-dir",
            str(tmp_path / "brain"),
            *conv_flags,
        ]
    )
    assert rc == 0
    assert recorded[3][1:] == [
        "scripts/agent_token_report.py",
        "--transcripts-dir",
        str(tmp_path / "brain"),
        *expected_token_tail,
        "--format",
        "json",
        "--output",
        ".agent_check/token_report.json",
    ]


def test_run_close_story_accepts_comma_conv_string(tmp_path: Path) -> None:
    repo, plan_path, env_info = _seed_close_repo(tmp_path, status="done")
    recorded: list[list[str]] = []

    def _fake_runner(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        recorded.append(cmd)
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="conv-a, conv-b",
        transcripts_dir=str(tmp_path / "brain"),
        env_info=env_info,
        runner=_fake_runner,
    )
    assert res.passed is True
    assert recorded[3][1:8] == [
        "scripts/agent_token_report.py",
        "--transcripts-dir",
        str(tmp_path / "brain"),
        "--conv",
        "conv-a",
        "--conv",
        "conv-b",
    ]
