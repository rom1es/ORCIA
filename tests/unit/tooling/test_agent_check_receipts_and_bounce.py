"""Unit tests for `agent_check` environment resolution, receipts, and bounce rule."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from scripts.agent_check_lib.budgets import run_stage_budget
from scripts.agent_check_lib.changes import detect_changed_files
from scripts.agent_check_lib.env import resolve_toolchain_env
from scripts.agent_check_lib.receipts import (
    SKIPPABLE_STAGES,
    BounceDecision,
    compute_code_digest,
    compute_docs_digest,
    compute_worktree_digest,
    evaluate_bounce_rule,
    has_matching_receipt,
    receipt_path_for,
    record_failure_state,
    write_receipt,
)
from scripts.agent_check_lib.runner_exec import CommandResult


def _init_temp_git_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "test@orcia.local"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "ORCIA Test"], cwd=repo, check=True)

    (repo / ".gitignore").write_text(".agent_check/\n.venv/\n", encoding="utf-8")
    (repo / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\npythonpath = ["packages/a/src", "."]\n',
        encoding="utf-8",
    )
    (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
    (repo / "packages" / "a" / "src" / "pkg_a").mkdir(parents=True)
    (repo / "packages" / "a" / "src" / "pkg_a" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "packages" / "a" / "src" / "pkg_a" / "mod.py").write_text(
        "VALUE = 1\n", encoding="utf-8"
    )
    (repo / "docs").mkdir()
    (repo / "docs" / "note.md").write_text("# Note\n", encoding="utf-8")
    (repo / "scripts" / "agent_check_lib").mkdir(parents=True)
    (repo / "scripts" / "agent_check.py").write_text("# runner\n", encoding="utf-8")
    (repo / "scripts" / "agent_check_lib" / "__init__.py").write_text("", encoding="utf-8")

    venv_bin = repo / ".venv" / "bin"
    venv_bin.mkdir(parents=True)
    python_exe = venv_bin / "python"
    python_exe.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    python_exe.chmod(0o755)
    sp = repo / ".venv" / "lib" / "python3.12" / "site-packages"
    (sp / "ruff-0.8.0.dist-info").mkdir(parents=True)
    (sp / "ruff-0.8.0.dist-info" / "METADATA").write_text(
        "Name: ruff\nVersion: 0.8.0\n", encoding="utf-8"
    )

    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)
    return repo


def test_resolve_toolchain_env_auto_builds_pythonpath_and_venv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _init_temp_git_repo(tmp_path)
    monkeypatch.delenv("ORCIA_VENV", raising=False)
    monkeypatch.setenv("PYTHONPATH", "/unrelated/path")

    env_info = resolve_toolchain_env(repo)
    assert env_info.venv_dir == repo / ".venv"
    assert env_info.python_bin == repo / ".venv" / "bin" / "python"
    expected_prefix = f"{repo / 'packages' / 'a' / 'src'}{os.pathsep}{repo}"
    assert env_info.pythonpath.startswith(expected_prefix)


def test_resolve_toolchain_env_uses_orcia_venv_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _init_temp_git_repo(tmp_path)
    alt_venv = tmp_path / "alt_venv"
    (alt_venv / "bin").mkdir(parents=True)
    alt_py = alt_venv / "bin" / "python"
    alt_py.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    alt_py.chmod(0o755)
    # Remove local .venv
    for child in sorted((repo / ".venv").rglob("*"), reverse=True):
        child.unlink() if child.is_file() else child.rmdir()
    (repo / ".venv").rmdir()
    monkeypatch.setenv("ORCIA_VENV", str(alt_venv))

    env_info = resolve_toolchain_env(repo)
    assert env_info.venv_dir == alt_venv


def test_receipt_digest_determinism_and_single_byte_invalidation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _init_temp_git_repo(tmp_path)
    monkeypatch.setenv("ORCIA_SECRET_TOKEN", "super-secret-value-123")
    env_info = resolve_toolchain_env(repo)

    d1 = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    d2 = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d1 == d2
    assert len(d1) == 64

    receipt_path = write_receipt(repo, "static", d1, summary="5 gates in 0.5s")
    assert receipt_path.name == f"static-{d1}.json"
    receipt_text = receipt_path.read_text(encoding="utf-8")
    assert "super-secret-value-123" not in receipt_text
    assert json.loads(receipt_text)["digest"] == d1
    assert has_matching_receipt(repo, "static", d1) is True

    # 1. Single-byte edit to tracked file invalidates
    (repo / "packages" / "a" / "src" / "pkg_a" / "mod.py").write_text(
        "VALUE = 2\n", encoding="utf-8"
    )
    d_mod = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_mod != d1
    assert has_matching_receipt(repo, "static", d_mod) is False

    # 2. Untracked non-ignored file invalidates
    (repo / "untracked.py").write_text("x = 1\n", encoding="utf-8")
    d_untracked = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_untracked != d_mod

    # 3. ORCIA_* env var change invalidates
    monkeypatch.setenv("ORCIA_SECRET_TOKEN", "super-secret-value-124")
    d_env = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_env != d_untracked

    # 4. pnpm-lock.yaml change invalidates
    (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.1'\n", encoding="utf-8")
    d_lock = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_lock != d_env

    # 5. .venv dist-info change invalidates
    sp = repo / ".venv" / "lib" / "python3.12" / "site-packages"
    (sp / "ruff-0.8.0.dist-info" / "METADATA").write_text(
        "Name: ruff\nVersion: 0.8.1\n", encoding="utf-8"
    )
    d_venv = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_venv != d_lock

    # 6. Runner source hash change invalidates
    (repo / "scripts" / "agent_check.py").write_text("# runner v2\n", encoding="utf-8")
    d_runner = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_runner != d_venv


def test_detect_changed_files_and_bounce_rule(tmp_path: Path) -> None:
    repo = _init_temp_git_repo(tmp_path)
    assert detect_changed_files(repo) == []

    # Record a failure on unit test
    record_failure_state(
        repo,
        stage="impact",
        failed_check="pytest:tests/unit/test_mod.py",
        failed_tests=["tests/unit/test_mod.py::test_fail"],
    )

    # Docs-only change -> rerun ONLY the failed check
    (repo / "docs" / "note.md").write_text("# Updated Note\n", encoding="utf-8")
    assert detect_changed_files(repo) == ["docs/note.md"]
    decision_docs = evaluate_bounce_rule(repo)
    assert decision_docs.mode == BounceDecision.ONLY_FAILED_CHECK
    assert decision_docs.failed_check == "pytest:tests/unit/test_mod.py"

    # Non-docs change -> rerun Stage 1 + Stage 2 + failed check
    (repo / "packages" / "a" / "src" / "pkg_a" / "mod.py").write_text(
        "VALUE = 99\n", encoding="utf-8"
    )
    decision_code = evaluate_bounce_rule(repo)
    assert decision_code.mode == BounceDecision.STAGE1_STAGE2_AND_FAILED


@pytest.mark.story("AD17-08")
def test_receipt_invalidation_covers_venv_config_orcia_env_and_runner_lib_axes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _init_temp_git_repo(tmp_path)
    (repo / "scripts" / "test_budgets.json").write_text(
        '{"slow_unit_test_allowlist": []}\n', encoding="utf-8"
    )
    (repo / "scripts" / "lint_tests_ratchet.json").write_text(
        '{"no_assertion_tests_allowlist": []}\n', encoding="utf-8"
    )
    (repo / "scripts" / "agent_check_lib" / "helper.py").write_text("X = 1\n", encoding="utf-8")
    monkeypatch.delenv("ORCIA_SENSITIVE_TOKEN", raising=False)
    env_info = resolve_toolchain_env(repo)

    d0 = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    write_receipt(repo, "static", d0, summary="ok")
    assert has_matching_receipt(repo, "static", d0) is True

    # Unrelated env var leaves digest unchanged
    monkeypatch.setenv("UNRELATED_DIAGNOSTIC_FLAG", "noise-123")
    assert compute_worktree_digest(repo, env_info, node_version="v22.0.0") == d0
    assert has_matching_receipt(repo, "static", d0) is True

    # Axis 1: ORCIA_* env add / edit / remove invalidates & never leaks raw secret
    monkeypatch.setenv("ORCIA_SENSITIVE_TOKEN", "raw-secret-token-alpha")
    d_env_add = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_env_add != d0
    assert has_matching_receipt(repo, "static", d_env_add) is False
    env_receipt = write_receipt(repo, "static", d_env_add, summary="with-env")
    assert "raw-secret-token-alpha" not in env_receipt.read_text(encoding="utf-8")

    monkeypatch.setenv("ORCIA_SENSITIVE_TOKEN", "raw-secret-token-beta")
    d_env_edit = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_env_edit != d_env_add
    assert has_matching_receipt(repo, "static", d_env_edit) is False

    monkeypatch.delenv("ORCIA_SENSITIVE_TOKEN")
    d_env_del = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_env_del == d0

    # Axis 2: .venv/*.dist-info add / edit / remove invalidates
    sp = repo / ".venv" / "lib" / "python3.12" / "site-packages"
    extra_dist = sp / "pytest_cov-6.0.0.dist-info"
    extra_dist.mkdir(parents=True)
    (extra_dist / "METADATA").write_text("Name: pytest-cov\nVersion: 6.0.0\n", encoding="utf-8")
    d_venv_add = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_venv_add != d0
    assert has_matching_receipt(repo, "static", d_venv_add) is False

    (extra_dist / "METADATA").write_text("Name: pytest-cov\nVersion: 6.1.0\n", encoding="utf-8")
    d_venv_edit = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_venv_edit != d_venv_add

    shutil.rmtree(extra_dist)
    assert compute_worktree_digest(repo, env_info, node_version="v22.0.0") == d0

    # Axis 3: Governance JSON configs invalidate
    (repo / "scripts" / "test_budgets.json").write_text(
        '{"slow_unit_test_allowlist": ["tests/unit/a.py::test_slow"]}\n', encoding="utf-8"
    )
    d_budgets = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_budgets != d0
    assert has_matching_receipt(repo, "static", d_budgets) is False

    (repo / "scripts" / "lint_tests_ratchet.json").write_text(
        '{"no_assertion_tests_allowlist": ["tests/unit/a.py::test_x"]}\n', encoding="utf-8"
    )
    d_ratchet = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_ratchet != d_budgets
    assert has_matching_receipt(repo, "static", d_ratchet) is False

    # Axis 4: scripts/agent_check_lib/*.py edits invalidate
    (repo / "scripts" / "agent_check_lib" / "helper.py").write_text("X = 2\n", encoding="utf-8")
    d_lib = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    assert d_lib != d_ratchet
    assert has_matching_receipt(repo, "static", d_lib) is False


def test_code_digest_ignores_implementation_artifacts_while_docs_digest_tracks_them(
    tmp_path: Path,
) -> None:
    repo = _init_temp_git_repo(tmp_path)
    art_dir = repo / "docs" / "implementation-artifacts" / "bmad" / "epic-1"
    art_dir.mkdir(parents=True)
    plan_file = art_dir / "story-1-plan.md"
    plan_file.write_text("# Plan v1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "add plan"], cwd=repo, check=True)

    env_info = resolve_toolchain_env(repo)
    c0 = compute_code_digest(repo, env_info, node_version="v22.0.0")
    w0 = compute_worktree_digest(repo, env_info, node_version="v22.0.0")
    docs0 = compute_docs_digest(repo)

    # Editing or adding implementation artifacts keeps code_digest identical
    plan_file.write_text("# Plan v2\n", encoding="utf-8")
    (art_dir / "tlr.md").write_text("# TLR\n", encoding="utf-8")
    assert compute_code_digest(repo, env_info, node_version="v22.0.0") == c0
    assert compute_worktree_digest(repo, env_info, node_version="v22.0.0") != w0
    assert compute_docs_digest(repo) != docs0

    # Editing source code under packages/ changes code_digest
    (repo / "packages" / "a" / "src" / "pkg_a" / "mod.py").write_text(
        "VALUE = 42\n", encoding="utf-8"
    )
    assert compute_code_digest(repo, env_info, node_version="v22.0.0") != c0


def test_budget_stage_receipt_caching_invalidation_and_no_skip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import scripts.agent_check_lib.budgets as budgets_mod

    assert "budget" in SKIPPABLE_STAGES
    repo = _init_temp_git_repo(tmp_path)
    (repo / "scripts" / "test_budgets.json").write_text(
        json.dumps(
            {
                "raw_suite_budgets_s": {"tests/unit": 120.0, "evals_security_contract": 45.0},
                "max_unit_test_duration_s": 1.0,
                "slow_unit_test_allowlist": [],
            }
        ),
        encoding="utf-8",
    )
    art_dir = repo / "docs" / "implementation-artifacts" / "bmad" / "epic-2"
    art_dir.mkdir(parents=True)
    plan_file = art_dir / "story-2-plan.md"
    plan_file.write_text("# Plan v1\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "budget config"], cwd=repo, check=True)

    env_info = resolve_toolchain_env(repo)
    calls: list[list[str]] = []
    fail_next = False

    def _fake_run_cmd(
        cmd: list[str], cwd: Path, env: dict[str, str], *, timeout_s: float = 300.0
    ) -> CommandResult:
        _ = cwd, env, timeout_s
        calls.append(cmd)
        if fail_next:
            return CommandResult(returncode=1, stdout="", stderr="failed\n")
        for arg in cmd:
            if arg.startswith("--junitxml="):
                Path(arg.split("=", 1)[1]).write_text(
                    '<testsuite><testcase classname="tests.unit.a" name="test_ok" time="0.05"/>'
                    "</testsuite>",
                    encoding="utf-8",
                )
        return CommandResult(returncode=0, stdout="ok\n", stderr="")

    monkeypatch.setattr(budgets_mod, "run_cmd", _fake_run_cmd)
    d0 = compute_code_digest(repo, env_info)

    # First run executes both raw suites and writes the code-digest receipt.
    assert run_stage_budget(env_info) == 0
    assert len(calls) == 2
    assert receipt_path_for(repo, "budget", d0).is_file()
    capsys.readouterr()

    # Unchanged retry and doc-only edits skip without invoking pytest.
    plan_file.write_text("# Plan v2\n", encoding="utf-8")
    (art_dir / "tlr.md").write_text("# TLR\n", encoding="utf-8")
    assert run_stage_budget(env_info) == 0
    assert len(calls) == 2
    assert f"SKIP [budget]: receipt {d0[:12]}" in capsys.readouterr().out

    # `--no-skip` and `--max-unit-test-s` overrides bypass receipt reuse.
    assert run_stage_budget(env_info, no_skip=True) == 0
    assert run_stage_budget(env_info, max_unit_test_s=2.5) == 0
    assert len(calls) == 6
    capsys.readouterr()

    # Editing test_budgets.json invalidates the receipt and skips again on next retry.
    (repo / "scripts" / "test_budgets.json").write_text(
        json.dumps(
            {
                "raw_suite_budgets_s": {"tests/unit": 90.0, "evals_security_contract": 45.0},
                "max_unit_test_duration_s": 1.0,
                "slow_unit_test_allowlist": [],
            }
        ),
        encoding="utf-8",
    )
    d1 = compute_code_digest(repo, env_info)
    assert d1 != d0
    assert run_stage_budget(env_info) == 0
    assert len(calls) == 8
    assert receipt_path_for(repo, "budget", d1).is_file()
    capsys.readouterr()

    # Source edit invalidates receipt, and a failing run never persists a new receipt.
    (repo / "packages" / "a" / "src" / "pkg_a" / "mod.py").write_text(
        "VALUE = 99\n", encoding="utf-8"
    )
    d2 = compute_code_digest(repo, env_info)
    assert d2 != d1
    fail_next = True
    assert run_stage_budget(env_info) == 1
    assert len(calls) == 9
    assert not receipt_path_for(repo, "budget", d2).is_file()
