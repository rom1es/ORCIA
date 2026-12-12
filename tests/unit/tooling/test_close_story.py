"""Unit tests for `scripts/agent_check_lib/close_story.py` (`REQ-01`, `REQ-02`, `INV-4`)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from scripts.agent_check import main as agent_check_main
from scripts.agent_check_lib.close_story import main as close_story_main
from scripts.agent_check_lib.close_story import run_close_story
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.receipts import (
    compute_worktree_digest,
    has_matching_full_receipt,
    receipt_path_for,
    write_full_receipt,
)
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


def _seed_full_receipt_repo(
    tmp_path: Path, *, override_receipt_base: str | None = None
) -> tuple[Path, Path, ToolchainEnv, str, Path, str]:
    repo, plan_path, env_info = _seed_close_repo(tmp_path, status="built")
    py_file = repo / "packages" / "sample.py"
    py_file.parent.mkdir(parents=True, exist_ok=True)
    py_file.write_text("VALUE = 1\n", encoding="utf-8")
    (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
    for args in (
        ("init", "-q"),
        ("config", "user.email", "t@orcia"),
        ("config", "user.name", "T"),
        ("add", "."),
        ("commit", "-q", "-m", "base"),
    ):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    base_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    py_file.write_text("VALUE = 2\n", encoding="utf-8")
    cov_xml = repo / ".agent_check" / "coverage.xml"
    cov_xml.parent.mkdir(parents=True, exist_ok=True)
    cov_xml.write_text("<coverage/>\n", encoding="utf-8")
    digest = compute_worktree_digest(repo, env_info)
    rev = override_receipt_base or base_sha
    write_full_receipt(repo, digest, base_rev=rev, skip_docs_site=True, coverage_xml_path=cov_xml)
    return repo, plan_path, env_info, base_sha, cov_xml, digest


def test_close_story_default_runner_uses_per_step_timeouts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo, plan_path, env_info = _seed_close_repo(tmp_path, status="built")
    timeouts: list[float] = []

    def _fake_cmd(
        _c: list[str], _cwd: Path, _e: dict[str, str], *, timeout_s: float = 300.0
    ) -> CommandResult:
        timeouts.append(timeout_s)
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    monkeypatch.setattr("scripts.agent_check_lib.close_story.run_cmd", _fake_cmd)
    res = run_close_story(plan_path=plan_path, repo_root=repo, story="1", env_info=env_info)
    assert res.passed is True
    assert timeouts == [1800.0, 900.0, 600.0, 600.0, 600.0, 600.0, 600.0, 600.0]


def test_close_story_skips_full_with_valid_fresh_receipt(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, plan_path, env, base_sha, _cov, digest = _seed_full_receipt_repo(tmp_path)
    assert not has_matching_full_receipt(
        repo, digest, base_rev=base_sha, skip_docs_site=False, require_coverage_xml=True
    )
    executed: list[list[str]] = []

    def _ok(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    res = run_close_story(
        plan_path=plan_path, repo_root=repo, story="1", base_rev=base_sha, env_info=env, runner=_ok
    )
    assert res.passed is True and res.steps_executed == 7 and res.total_steps == 8
    assert "SKIP [full]: receipt" in capsys.readouterr().out
    assert executed[0][1:5] == ["scripts/agent_check.py", "gate", "--profile", "pre-merge"]


@pytest.mark.parametrize(
    "reason",
    ["dirty_tree", "base_rev_mismatch", "missing_cov", "stale_cov", "corrupt_json", "no_skip"],
)
def test_close_story_reruns_full_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reason: str
) -> None:
    bad_rev = "deadbeef" if reason == "base_rev_mismatch" else None
    r, p, e, b, cov_xml, digest = _seed_full_receipt_repo(tmp_path, override_receipt_base=bad_rev)
    if reason == "dirty_tree":
        (r / "packages" / "sample.py").write_text("VALUE = 3\n", encoding="utf-8")
    elif reason == "missing_cov":
        cov_xml.unlink()
    elif reason == "stale_cov":
        cov_xml.write_text("<coverage stale='1'/>\n", encoding="utf-8")
    elif reason == "corrupt_json":
        receipt_path_for(r, "full", digest).write_text("{bad", encoding="utf-8")

    executed: list[list[str]] = []

    def _ok(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    if reason == "no_skip":
        monkeypatch.setattr("scripts.agent_check_lib.close_story._default_runner", _ok)
        monkeypatch.setattr(
            "scripts.agent_check_lib.close_story.resolve_toolchain_env", lambda _: e
        )
        cli = ["close-story", "--root", str(r), "--plan", str(p), "--base-rev", b, "--no-skip"]
        assert agent_check_main(cli) == 0
    else:
        res = run_close_story(
            plan_path=p, repo_root=r, story="1", base_rev=b, env_info=e, runner=_ok
        )
        assert res.passed is True and res.steps_executed == 8
    assert len(executed) == 8 and executed[0][1:3] == ["scripts/agent_check.py", "full"]
