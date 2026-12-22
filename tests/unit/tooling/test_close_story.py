"""Unit tests for `scripts/agent_check_lib/close_story.py` (`REQ-01`, `REQ-02`, `INV-4`)."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from scripts.agent_check import main as agent_check_main
from scripts.agent_check_lib.close_story import main as close_story_main
from scripts.agent_check_lib.close_story import run_close_story
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.receipts import (
    compute_code_digest,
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
    ad17_status: str = "Extend",
    include_l5: bool = True,
    plan_conv_id: str | None = None,
    exec_conv_ids: str | list[str] | None = None,
) -> tuple[Path, Path, ToolchainEnv]:
    repo = tmp_path / "repo"
    (repo / ".venv" / "bin").mkdir(parents=True)
    for name in ("python", "ruff", "mypy", "lint-imports"):
        (repo / ".venv" / "bin" / name).write_text("#!/bin/sh\n", encoding="utf-8")
    plan_dir = repo / "docs" / "implementation-artifacts" / "bmad" / "epic-test" / "tickets"
    plan_dir.mkdir(parents=True)
    plan_path = plan_dir / "story-1-sample-plan.md"
    l5_row = "| L5 | N/A | none | No UI E2E flow changed |\n" if include_l5 else ""
    conv_line = f"plan_conv_id: '{plan_conv_id}'\n" if plan_conv_id is not None else ""
    if isinstance(exec_conv_ids, list):
        exec_items = ", ".join(f"'{item}'" for item in exec_conv_ids)
        exec_line = f"exec_conv_ids: [{exec_items}]\n"
    elif exec_conv_ids is not None:
        exec_line = f"exec_conv_ids: '{exec_conv_ids}'\n"
    else:
        exec_line = ""
    plan_path.write_text(
        f"---\ntitle: 'Sample Story'\nticket: '1'\nstatus: {status}\n"
        f"{conv_line}{exec_line}"
        f"baseline_revision: '{baseline_revision}'\n---\n\n# Plan\n\n"
        "## Verification\n\n### AD-17 Test Delta\n\n"
        "| Layer | Action | Targets | Justification |\n"
        "| :--- | :--- | :--- | :--- |\n"
        f"| L1a | {ad17_status} | `tests/unit/a.py` | Unit contract |\n"
        "| L1b | N/A | none | No Vitest delta |\n"
        "| L2 | N/A | none | No PG18 delta |\n"
        "| L3 | N/A | none | No live LLM delta |\n"
        "| L4 | N/A | none | No contract fuzz delta |\n"
        "| Security | N/A | none | No security delta |\n"
        f"{l5_row}",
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


def _rec_ok(
    executed: list[list[str]],
) -> Callable[[list[str], Path, dict[str, str]], CommandResult]:
    def _runner(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        return CommandResult(0, "", "")

    return _runner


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
    assert "PASS [close-story]: 11/11 steps completed for 1" in capsys.readouterr().out
    assert len(recorded) == 11
    assert all(cwd == repo.resolve() for _, cwd in recorded)

    cmds = [cmd for cmd, _ in recorded]
    assert cmds[0] == [str(env_info.ruff_bin), "check", "."]
    assert cmds[1] == [str(env_info.ruff_bin), "format", "--check", "."]
    assert cmds[2][1:] == [
        "scripts/agent_check.py",
        "gate",
        "--profile",
        "pre-merge",
        "--base-rev",
        "abc1234def5678",  # pragma: allowlist secret
        "--skip-docs-site",
        "--skip-coverage",
    ]
    assert cmds[3][1:] == ["scripts/agent_check.py", "budget"]
    assert cmds[4][1:] == [
        "scripts/agent_check.py",
        "full",
        "--base-rev",
        "abc1234def5678",  # pragma: allowlist secret
        "--skip-docs-site",
    ]
    assert cmds[5][1:] == [
        "scripts/agent_check.py",
        "gate",
        "--profile",
        "pre-merge",
        "--base-rev",
        "abc1234def5678",  # pragma: allowlist secret
        "--skip-docs-site",
        "--reuse-fast-verdict",
    ]
    assert cmds[6][1:] == [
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
    assert cmds[7][1:3] == ["scripts/generate_story_tlr.py", "--repo-root"]
    assert "--story" in cmds[7] and "1" in cmds[7]
    assert "--domain" in cmds[7] and "Governance (feature)" in cmds[7]
    assert "--date" in cmds[7] and "2026-12-11" in cmds[7]
    assert "--mutmut-results" in cmds[7]
    assert cmds[7][-1] == "--sync-index"
    assert cmds[8] == ["pnpm", "site:sync"]
    assert cmds[9][1:] == ["scripts/check_implementation_docs.py"]
    assert cmds[10] == ["pnpm", "site:check"]


def test_close_story_fails_fast_on_step_error(tmp_path: Path) -> None:
    repo, plan_path, env_info = _seed_close_repo(tmp_path, status="built")
    executed: list[list[str]] = []

    def _failing_runner(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        if len(executed) == 4:
            return CommandResult(returncode=2, stdout="", stderr="budget exceeded\n")
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="conv-exec-1",
        transcripts_dir=str(tmp_path / "no-brain"),
        env_info=env_info,
        runner=_failing_runner,
    )
    assert res.passed is False
    assert res.steps_executed == 4
    assert res.failed_step == "budget"
    assert res.returncode == 2
    assert "step 4/11 (budget)" in res.message
    assert len(executed) == 4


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
        (["--conv", " , "], []),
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
    assert recorded[6][1:] == [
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
    assert recorded[6][1:8] == [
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
    digest = compute_code_digest(repo, env_info)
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
    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="conv-exec-1",
        transcripts_dir=str(tmp_path / "no-brain"),
        env_info=env_info,
    )
    assert res.passed is True
    assert timeouts == [
        600.0,
        600.0,
        600.0,
        600.0,
        1800.0,
        900.0,
        600.0,
        600.0,
        600.0,
        600.0,
        600.0,
    ]


def test_close_story_skips_full_with_valid_fresh_receipt(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, plan_path, env, base_sha, _cov, digest = _seed_full_receipt_repo(tmp_path)
    assert not has_matching_full_receipt(
        repo, digest, base_rev=base_sha, skip_docs_site=False, require_coverage_xml=True
    )
    receipt_data = json.loads(receipt_path_for(repo, "full", digest).read_text(encoding="utf-8"))
    assert len(str(receipt_data.get("docs_digest") or "")) == 64
    executed: list[list[str]] = []

    def _ok(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="conv-exec-1",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base_sha,
        env_info=env,
        runner=_ok,
    )
    assert res.passed is True and res.steps_executed == 11 and res.total_steps == 12
    assert "SKIP [full]: receipt" in capsys.readouterr().out
    assert executed[0][1:] == ["check", "."]
    assert executed[2][1:3] == ["--strict", "packages/sample.py"]
    assert executed[5][1:5] == ["scripts/agent_check.py", "gate", "--profile", "pre-merge"]


@pytest.mark.parametrize(
    "reason",
    [
        "dirty_tree",
        "base_rev_mismatch",
        "missing_cov",
        "empty_cov",
        "stale_cov",
        "corrupt_json",
        "no_skip",
    ],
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
    elif reason == "empty_cov":
        cov_xml.write_text("", encoding="utf-8")
    elif reason == "stale_cov":
        cov_xml.write_text("<coverage stale='1'/>\n", encoding="utf-8")
    elif reason == "corrupt_json":
        receipt_path_for(r, "full", digest).write_text("{bad", encoding="utf-8")

    executed: list[list[str]] = []

    def _ok(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        if cmd[1:3] == ["scripts/agent_check.py", "full"] and reason in {
            "missing_cov",
            "empty_cov",
        }:
            cov_xml.write_text("<coverage/>\n", encoding="utf-8")
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    if reason == "no_skip":
        monkeypatch.setattr("scripts.agent_check_lib.close_story._default_runner", _ok)
        monkeypatch.setattr(
            "scripts.agent_check_lib.close_story.resolve_toolchain_env", lambda _: e
        )
        cli = [
            "close-story",
            "--root",
            str(r),
            "--plan",
            str(p),
            "--base-rev",
            b,
            "--conv",
            "conv-exec-1",
            "--transcripts-dir",
            str(tmp_path / "no-brain"),
            "--no-skip",
        ]
        assert agent_check_main(cli) == 0
    else:
        res = run_close_story(
            plan_path=p,
            repo_root=r,
            story="1",
            conv="conv-exec-1",
            transcripts_dir=str(tmp_path / "no-brain"),
            base_rev=b,
            env_info=e,
            runner=_ok,
        )
        assert res.passed is True and res.steps_executed == 12
    assert len(executed) == 12
    assert executed[2][1:3] == ["--strict", "packages/sample.py"]
    assert executed[5][1:3] == ["scripts/agent_check.py", "full"]
    if reason == "missing_cov":
        assert "--no-skip" in executed[5]


@pytest.mark.parametrize(
    ("kwargs", "expected_err"),
    [
        ({"ad17_status": "Add"}, "Invalid AD-17 status"),
        ({"include_l5": False}, "missing layers: L5"),
    ],
)
def test_close_story_fails_before_full_on_invalid_ad17_plan(
    tmp_path: Path, kwargs: dict[str, object], expected_err: str
) -> None:
    repo, plan_path, env_info = _seed_close_repo(
        tmp_path,
        status="built",
        plan_conv_id="plan-uuid-ad17",
        **kwargs,  # type: ignore[arg-type]
    )
    executed: list[list[str]] = []
    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        env_info=env_info,
        runner=_rec_ok(executed),
    )
    assert res.passed is False
    assert res.failed_step == "preconditions"
    assert expected_err in res.message
    assert executed == []


def test_close_story_fails_before_full_on_ruff_failure_and_skips_full_on_doc_edit(
    tmp_path: Path,
) -> None:
    repo, plan_path, env, base_sha, _cov, _digest = _seed_full_receipt_repo(tmp_path)
    executed: list[list[str]] = []

    def _fail_ruff(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        if cmd[1] == "check":
            return CommandResult(returncode=1, stdout="E501\n", stderr="")
        return CommandResult(returncode=0, stdout="", stderr="")

    res_fail = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="conv-exec-1",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base_sha,
        env_info=env,
        runner=_fail_ruff,
    )
    assert res_fail.passed is False
    assert res_fail.failed_step == "ruff-check"
    assert executed == [[str(env.ruff_bin), "check", "."]]

    # Editing plan/TLR docs under docs/implementation-artifacts/** keeps full receipt valid!
    plan_path.write_text(
        plan_path.read_text(encoding="utf-8") + "\n<!-- note -->\n", encoding="utf-8"
    )
    (repo / "docs" / "implementation-artifacts" / "extra-tlr.md").write_text(
        "# TLR\n", encoding="utf-8"
    )
    executed.clear()
    res_skip = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="conv-exec-1",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base_sha,
        env_info=env,
        runner=_rec_ok(executed),
    )
    assert res_skip.passed is True
    assert res_skip.steps_executed == 11
    assert not any(cmd[1:3] == ["scripts/agent_check.py", "full"] for cmd in executed)


def test_close_story_forwards_plan_conv_id_and_never_falls_back_to_story(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    repo, plan_path, env_info = _seed_close_repo(
        tmp_path, status="built", plan_conv_id="plan-uuid-001"
    )
    executed: list[list[str]] = []
    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="exec-uuid-002",
        transcripts_dir=str(tmp_path / "brain"),
        env_info=env_info,
        runner=_rec_ok(executed),
    )
    assert res.passed is True
    token_cmd = executed[6]
    assert token_cmd[1:] == [
        "scripts/agent_token_report.py",
        "--transcripts-dir",
        str(tmp_path / "brain"),
        "--conv",
        "plan-uuid-001",
        "--conv",
        "exec-uuid-002",
        "--format",
        "json",
        "--output",
        ".agent_check/token_report.json",
    ]
    assert "--story" not in token_cmd


@pytest.mark.parametrize("plan_conv_id", [None, "", "TBD", "<uuid>", "none"])
def test_close_story_rejects_bad_plan_conv_id_when_transcripts_dir_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, plan_conv_id: str | None
) -> None:
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    tdir = tmp_path / "brain"
    tdir.mkdir()
    repo, plan_path, env_info = _seed_close_repo(
        tmp_path, status="built", plan_conv_id=plan_conv_id
    )
    executed: list[list[str]] = []
    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="exec-uuid-1",
        transcripts_dir=str(tdir),
        env_info=env_info,
        runner=_rec_ok(executed),
    )
    assert res.passed is False
    assert res.steps_executed == 0
    assert res.failed_step == "preconditions"
    assert res.returncode == 1
    assert "plan_conv_id" in res.message
    assert executed == []


def test_close_story_fails_fast_without_exec_conv_when_transcripts_dir_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    tdir = tmp_path / "brain"
    tdir.mkdir()
    repo, plan_path, env_info = _seed_close_repo(
        tmp_path, status="built", plan_conv_id="plan-uuid-only"
    )
    executed: list[list[str]] = []
    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        transcripts_dir=str(tdir),
        env_info=env_info,
        runner=_rec_ok(executed),
    )
    assert res.passed is False
    assert res.steps_executed == 0
    assert res.failed_step == "preconditions"
    assert res.returncode == 1
    assert "Missing execution conversation ID" in res.message
    assert executed == []


@pytest.mark.parametrize(
    ("exec_conv_ids", "cli_conv", "expected_convs"),
    [
        (
            ["exec-a", "exec-b"],
            None,
            ["plan-uuid-001", "exec-a", "exec-b"],
        ),
        (
            "exec-a, exec-b",
            "exec-b,exec-c",
            ["plan-uuid-001", "exec-a", "exec-b", "exec-c"],
        ),
    ],
)
def test_close_story_merges_frontmatter_exec_conv_ids_and_cli_deduplicated(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    exec_conv_ids: str | list[str],
    cli_conv: str | None,
    expected_convs: list[str],
) -> None:
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    tdir = tmp_path / "brain"
    tdir.mkdir()
    repo, plan_path, env_info = _seed_close_repo(
        tmp_path,
        status="built",
        plan_conv_id="plan-uuid-001",
        exec_conv_ids=exec_conv_ids,
    )
    executed: list[list[str]] = []
    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv=cli_conv,
        transcripts_dir=str(tdir),
        env_info=env_info,
        runner=_rec_ok(executed),
    )
    assert res.passed is True
    token_cmd = executed[6]
    forwarded = [token_cmd[i + 1] for i, tok in enumerate(token_cmd) if tok == "--conv"]
    assert forwarded == expected_convs


@pytest.mark.parametrize("bad_exec", [["valid-exec", "TBD"], "<exec_a_uuid>", "none"])
@pytest.mark.parametrize("with_tdir", [True, False])
def test_close_story_rejects_placeholder_exec_conv_ids(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    bad_exec: str | list[str],
    with_tdir: bool,
) -> None:
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    tdir = tmp_path / "brain"
    if with_tdir:
        tdir.mkdir()
    repo, plan_path, env_info = _seed_close_repo(
        tmp_path,
        status="built",
        plan_conv_id="plan-uuid-001",
        exec_conv_ids=bad_exec,
    )
    executed: list[list[str]] = []
    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="exec-cli-ok",
        transcripts_dir=str(tdir),
        env_info=env_info,
        runner=_rec_ok(executed),
    )
    assert res.passed is False
    assert res.steps_executed == 0
    assert res.failed_step == "preconditions"
    assert "exec_conv_ids" in res.message
    assert executed == []


def test_close_story_syncs_tlr_readme_before_check_docs_and_exit(tmp_path: Path) -> None:
    from scripts import generate_tlr_index

    repo, plan_path, env_info = _seed_close_repo(tmp_path, status="built")
    tlr_dir = repo / "docs" / "implementation-artifacts" / "tech-lead-reports"
    tlr_dir.mkdir(parents=True)
    report_name = "2026-12-19-sample-story-tech-lead-report.md"
    (tlr_dir / report_name).write_text(
        "---\ndate: '2026-12-19'\nstory: '1'\ndomain: 'Tooling'\nsummary: 'Sample summary'\n---\n"
        "# Sample Report\n",
        encoding="utf-8",
    )
    readme = tlr_dir / "README.md"
    readme.write_text("# Stale Index\n", encoding="utf-8")

    observed_sync_at_check_docs: list[int] = []

    def _runner(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        if cmd[1:] == ["scripts/check_implementation_docs.py"]:
            observed_sync_at_check_docs.append(
                generate_tlr_index.run(tlr_dir, legacy_path=None, check=True)
            )
        return CommandResult(0, "", "")

    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="exec-uuid-sync",
        transcripts_dir=str(tmp_path / "no-brain"),
        env_info=env_info,
        runner=_runner,
    )
    assert res.passed is True
    assert observed_sync_at_check_docs == [0]
    assert generate_tlr_index.run(tlr_dir, legacy_path=None, check=True) == 0
    assert report_name in readme.read_text(encoding="utf-8")


def test_close_story_defaults_brain_dir_omits_when_absent_and_sanitizes_story(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo, plan_path, env_info = _seed_close_repo(
        tmp_path, status="built", plan_conv_id="plan-uuid-brain"
    )
    fake_home = tmp_path / "home"
    brain_dir = fake_home / ".gemini" / "antigravity" / "brain"
    brain_dir.mkdir(parents=True)
    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
    monkeypatch.setattr(Path, "home", lambda: fake_home)

    captured_cmds: list[list[str]] = []
    captured_envs: list[dict[str, str]] = []

    def _rec(cmd: list[str], _cwd: Path, env: dict[str, str]) -> CommandResult:
        captured_cmds.append(cmd)
        captured_envs.append(dict(env))
        return CommandResult(0, "", "")

    monkeypatch.setattr("scripts.agent_check_lib.close_story._default_runner", _rec)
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
            "docs/bmad/backlog/story-4-foo-plan.md",
            "--conv",
            "conv-exec-brain",
        ]
    )
    assert rc == 0
    assert captured_envs[0]["ORCIA_TRANSCRIPTS_DIR"] == str(brain_dir)
    token_cmd = next(c for c in captured_cmds if c[1:] and c[1] == "scripts/agent_token_report.py")
    assert ["--transcripts-dir", str(brain_dir)] == token_cmd[2:4]
    tlr_cmd = next(c for c in captured_cmds if c[1:] and c[1] == "scripts/generate_story_tlr.py")
    assert tlr_cmd[tlr_cmd.index("--story") + 1] == "story-4-foo"

    # Absent brain dir omits --transcripts-dir flag and allows missing exec conv
    captured_cmds.clear()
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "missing-home")
    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="..",
        env_info=env_info,
        runner=_rec,
    )
    assert res.passed is True
    token_cmd_absent = next(c for c in captured_cmds if c[1] == "scripts/agent_token_report.py")
    assert "--transcripts-dir" not in token_cmd_absent
    tlr_cmd_absent = next(c for c in captured_cmds if c[1] == "scripts/generate_story_tlr.py")
    assert "--story" not in tlr_cmd_absent


def test_close_story_fast_prechecks_mypy_and_ts_fail_fast_before_budget_and_full(
    tmp_path: Path,
) -> None:
    repo, plan_path, env, base_sha, _cov, _digest = _seed_full_receipt_repo(tmp_path)
    for rel in ("packages/ui", "apps/web"):
        pkg = repo / rel
        pkg.mkdir(parents=True, exist_ok=True)
        (pkg / "package.json").write_text('{"name": "pkg"}\n', encoding="utf-8")
        (pkg / "index.ts").write_text("export const x = 1;\n", encoding="utf-8")
    executed: list[list[str]] = []

    def _fail_ts(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        if cmd[:3] == ["pnpm", "--filter", "@orcia/web"]:
            return CommandResult(2, "", "TS2322 type error")
        return CommandResult(0, "", "")

    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="conv-exec-ts",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base_sha,
        env_info=env,
        runner=_fail_ts,
    )
    assert res.passed is False
    assert res.failed_step == "ts-typecheck:@orcia/web"
    assert executed[2] == [str(env.mypy_bin), "--strict", "packages/sample.py"]
    assert executed[3] == ["pnpm", "--filter", "@orcia/ui", "typecheck"]
    assert executed[4] == ["pnpm", "--filter", "@orcia/web", "typecheck"]
    assert not any("budget" in c or "full" in c for c in executed)

    executed.clear()

    def _fail_mypy(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed.append(cmd)
        if cmd[0] == str(env.mypy_bin):
            return CommandResult(1, "error: Incompatible types", "")
        return CommandResult(0, "", "")

    res_mypy = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="conv-exec-mypy",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base_sha,
        env_info=env,
        runner=_fail_mypy,
    )
    assert res_mypy.passed is False
    assert res_mypy.failed_step == "mypy"
    assert not any("budget" in c or "full" in c for c in executed)


def test_close_story_bounce_and_missing_coverage_xml_recovery(tmp_path: Path) -> None:
    from scripts.agent_check_lib.receipts import record_failure_state

    # Case 1: active bounce state forces full --no-skip
    repo, plan_path, env, base_sha, _cov, _digest = _seed_full_receipt_repo(tmp_path / "bounce")
    record_failure_state(repo, stage="full", failed_check="pytest:tests/unit", failed_tests=["t"])
    executed: list[list[str]] = []
    res = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="1",
        conv="conv-exec-b",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base_sha,
        env_info=env,
        runner=_rec_ok(executed),
    )
    assert res.passed is True
    full_cmd = next(c for c in executed if c[1:3] == ["scripts/agent_check.py", "full"])
    assert "--no-skip" in full_cmd

    # Case 2: coverage.xml disappears after full -> recovery runs full --no-skip before pre-merge
    repo2, plan2, env2, base2, cov2, _digest2 = _seed_full_receipt_repo(tmp_path / "recover")
    executed2: list[list[str]] = []

    def _drop_cov_in_budget(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed2.append(cmd)
        if cmd[1:3] == ["scripts/agent_check.py", "budget"]:
            cov2.unlink(missing_ok=True)
        if cmd[1:3] == ["scripts/agent_check.py", "full"]:
            return CommandResult(1, "", "recovery boom")
        return CommandResult(0, "", "")

    res_rec_fail = run_close_story(
        plan_path=plan2,
        repo_root=repo2,
        story="1",
        conv="conv-exec-r",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base2,
        env_info=env2,
        runner=_drop_cov_in_budget,
    )
    assert res_rec_fail.passed is False
    assert res_rec_fail.failed_step == "full-coverage-recovery"
    assert any(c[1:3] == ["scripts/agent_check.py", "full"] and "--no-skip" in c for c in executed2)
    assert not any(
        c[1:5] == ["scripts/agent_check.py", "gate", "--profile", "pre-merge"]
        and "--skip-coverage" not in c
        for c in executed2
    )

    # Case 2b: recovery succeeds and recreates coverage.xml -> pre-merge through site:check run
    repo2b, plan2b, env2b, base2b, cov2b, _d2b = _seed_full_receipt_repo(tmp_path / "recover_ok")
    executed2b: list[list[str]] = []

    def _recover_cov_ok(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed2b.append(cmd)
        if cmd[1:3] == ["scripts/agent_check.py", "budget"]:
            cov2b.unlink(missing_ok=True)
        if cmd[1:3] == ["scripts/agent_check.py", "full"]:
            cov2b.write_text("<coverage/>\n", encoding="utf-8")
        return CommandResult(0, "", "")

    res_rec_ok = run_close_story(
        plan_path=plan2b,
        repo_root=repo2b,
        story="1",
        conv="conv-exec-rok",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base2b,
        env_info=env2b,
        runner=_recover_cov_ok,
    )
    assert res_rec_ok.passed is True
    assert any(
        c[1:3] == ["scripts/agent_check.py", "full"] and "--no-skip" in c for c in executed2b
    )
    assert any(
        c[1:5] == ["scripts/agent_check.py", "gate", "--profile", "pre-merge"] for c in executed2b
    )
    assert any(c[-1] == "site:check" for c in executed2b)

    # Case 2c: recovery exits 0 without recreating coverage.xml -> still fails closed
    repo2c, plan2c, env2c, base2c, cov2c, _d2c = _seed_full_receipt_repo(tmp_path / "recover_empty")
    executed2c: list[list[str]] = []

    def _recover_no_xml(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        executed2c.append(cmd)
        if cmd[1:3] == ["scripts/agent_check.py", "budget"]:
            cov2c.unlink(missing_ok=True)
        return CommandResult(0, "", "")

    res_rec_empty = run_close_story(
        plan_path=plan2c,
        repo_root=repo2c,
        story="1",
        conv="conv-exec-rempty",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base2c,
        env_info=env2c,
        runner=_recover_no_xml,
    )
    assert res_rec_empty.passed is False
    assert res_rec_empty.failed_step == "full-coverage-recovery"
    assert not any(
        c[1:5] == ["scripts/agent_check.py", "gate", "--profile", "pre-merge"]
        and "--skip-coverage" not in c
        for c in executed2c
    )

    # Case 3: 0 Python diff skips coverage recovery even when coverage.xml is absent
    repo3, plan3, env3 = _seed_close_repo(tmp_path / "nopy", status="built")
    executed3: list[list[str]] = []
    res_nopy = run_close_story(
        plan_path=plan3,
        repo_root=repo3,
        story="1",
        conv="conv-exec-nopy",
        transcripts_dir=str(tmp_path / "no-brain"),
        env_info=env3,
        runner=_rec_ok(executed3),
    )
    assert res_nopy.passed is True
    assert sum(1 for c in executed3 if c[1:3] == ["scripts/agent_check.py", "full"]) == 1
