"""Unit tests for explicit `--base-rev` diff-cover and gate propagation (`P0-1`)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from scripts.agent_check import _build_parser
from scripts.agent_check_lib.coverage_gate import (
    _resolve_branch_touched_files,
    build_diff_cover_patch,
    run_combined_diff_cover,
)
from scripts.agent_check_lib.coverage_gate import main as coverage_gate_main
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.gate_runner import build_gate_plan
from scripts.agent_check_lib.runner_exec import CommandResult


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_main_repo(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "main_repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "ci@orcia.local")
    _git(repo, "config", "user.name", "ORCIA CI")
    for rel in (
        "scripts/lint_tests.py",
        "scripts/agent_check_lib/coverage_gate.py",
        "tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py",
        "tests/unit/test_integration_no_manual_app_state_audit.py",
        "packages/orcia-core/src/__init__.py",
    ):
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# init\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial")
    return repo, _git(repo, "rev-parse", "HEAD")


def _toolchain(repo: Path) -> ToolchainEnv:
    (repo / ".venv" / "bin").mkdir(parents=True, exist_ok=True)
    for name in ("ruff", "mypy", "lint-imports"):
        (repo / ".venv" / "bin" / name).write_text("#!/bin/sh\n", encoding="utf-8")
    return ToolchainEnv(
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


def test_build_diff_cover_patch_explicit_base_rev_on_clean_main_commit(tmp_path: Path) -> None:
    repo, base_sha = _init_main_repo(tmp_path)
    feat = repo / "packages" / "orcia-core" / "src" / "feature.py"
    feat.write_text("def compute(x: int) -> int:\n    return x + 1\n", encoding="utf-8")
    _git(repo, "add", "packages/orcia-core/src/feature.py")
    _git(repo, "commit", "-m", "feat: add feature directly on main")
    assert _git(repo, "status", "--porcelain") == ""

    default_patch = repo / ".agent_check" / "default.patch"
    assert build_diff_cover_patch(repo, out_path=default_patch) is False
    assert not default_patch.exists()

    explicit_patch = repo / ".agent_check" / "explicit.patch"
    assert build_diff_cover_patch(repo, out_path=explicit_patch, base_rev=base_sha) is True
    patch_text = explicit_patch.read_text(encoding="utf-8")
    assert "packages/orcia-core/src/feature.py" in patch_text
    assert "+def compute(x: int) -> int:" in patch_text
    assert _resolve_branch_touched_files(repo, base_rev=base_sha) == [
        "packages/orcia-core/src/feature.py"
    ]


def test_build_diff_cover_patch_explicit_base_rev_no_python_changes_returns_false(
    tmp_path: Path,
) -> None:
    repo, base_sha = _init_main_repo(tmp_path)
    readme = repo / "docs" / "README.md"
    readme.parent.mkdir(parents=True, exist_ok=True)
    readme.write_text("# Docs only\n", encoding="utf-8")
    _git(repo, "add", "docs/README.md")
    _git(repo, "commit", "-m", "docs: update readme on main")

    patch_path = repo / ".agent_check" / "docs_only.patch"
    assert build_diff_cover_patch(repo, out_path=patch_path, base_rev=base_sha) is False
    assert not patch_path.exists()


def test_build_diff_cover_patch_explicit_base_rev_combines_committed_dirty_and_untracked_py(
    tmp_path: Path,
) -> None:
    repo, base_sha = _init_main_repo(tmp_path)
    committed = repo / "packages" / "orcia-core" / "src" / "committed.py"
    committed.write_text("VAL = 1\n", encoding="utf-8")
    _git(repo, "add", "packages/orcia-core/src/committed.py")
    _git(repo, "commit", "-m", "feat: commit module on main")

    committed.write_text("VAL = 2\n", encoding="utf-8")
    untracked = repo / "scripts" / "untracked_helper.py"
    untracked.write_text("def helper() -> str:\n    return 'ok'\n", encoding="utf-8")

    patch_path = repo / ".agent_check" / "combined.patch"
    assert build_diff_cover_patch(repo, out_path=patch_path, base_rev=base_sha) is True
    patch_text = patch_path.read_text(encoding="utf-8")
    assert "packages/orcia-core/src/committed.py" in patch_text
    assert "+VAL = 2" in patch_text
    assert "scripts/untracked_helper.py" in patch_text


def test_build_diff_cover_patch_invalid_base_rev_raises_value_error(tmp_path: Path) -> None:
    repo, _base_sha = _init_main_repo(tmp_path)
    with pytest.raises(ValueError, match="Invalid --base-rev"):
        build_diff_cover_patch(
            repo,
            out_path=repo / ".agent_check" / "bad.patch",
            base_rev="0000000000000000000000000000000000000000",
        )


def test_gate_runner_and_agent_check_propagate_base_rev_on_clean_main(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, base_sha = _init_main_repo(tmp_path)
    env_info = _toolchain(repo)
    auth_mod = repo / "apps" / "api" / "src" / "orcia_api" / "routers" / "auth.py"
    auth_mod.parent.mkdir(parents=True, exist_ok=True)
    auth_mod.write_text("def login() -> bool:\n    return True\n", encoding="utf-8")
    _git(repo, "add", "apps/api/src/orcia_api/routers/auth.py")
    _git(repo, "commit", "-m", "feat: add auth route on main")

    cov_xml = repo / ".agent_check" / "coverage.xml"
    cov_xml.parent.mkdir(parents=True, exist_ok=True)
    cov_xml.write_text(
        "<coverage><packages><package><classes>\n"
        '  <class filename="orcia_api/routers/auth.py" line-rate="0.9" branch-rate="0.9"/>\n'
        "</classes></package></packages></coverage>\n",
        encoding="utf-8",
    )

    plan_without_base = build_gate_plan(
        env_info, profile="pre-merge", touched_files=[], coverage_xml_path=cov_xml
    )
    assert "diff-cover" not in [s.name for s in plan_without_base]

    plan_with_base = build_gate_plan(
        env_info,
        profile="pre-merge",
        touched_files=[],
        coverage_xml_path=cov_xml,
        base_rev=base_sha,
    )
    names = [s.name for s in plan_with_base]
    assert "coverage-gate" in names
    assert "diff-cover" in names
    cov_spec = next(s for s in plan_with_base if s.name == "coverage-gate")
    assert "--base-rev" in cov_spec.command
    assert base_sha in cov_spec.command

    rc_cov = coverage_gate_main(
        [
            "--xml",
            str(cov_xml),
            "--mode",
            "enforce",
            "--repo-root",
            str(repo),
            "--touched-only",
            "--base-rev",
            base_sha,
        ]
    )
    assert rc_cov == 0
    assert "touched_tier1=1" in capsys.readouterr().out

    seen_cmds: list[list[str]] = []

    def _fake_run(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
        seen_cmds.append(cmd)
        if "diff_cover.diff_cover_tool" in cmd:
            return CommandResult(0, "Total: 100%\nCoverage: 100%", "")
        return CommandResult(0, "", "")

    rc_dc, msg_dc = run_combined_diff_cover(
        env_info, run_cmd_fn=_fake_run, cov_env={}, base_rev=base_sha
    )
    assert rc_dc == 0
    assert "Coverage: 100%" in msg_dc
    assert any("diff_cover.diff_cover_tool" in cmd for cmd in seen_cmds)

    parser = _build_parser()
    parsed_full = parser.parse_args(["full", "--base-rev", base_sha])
    parsed_gate = parser.parse_args(["gate", "--profile", "pre-merge", "--base-rev", base_sha])
    assert parsed_full.base_rev == base_sha
    assert parsed_gate.base_rev == base_sha
