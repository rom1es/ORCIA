"""Unit tests for P2-5 SSOT wiring and P2-6 script bugfixes, receipts, and AST consolidation."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from scripts.agent_check import main as agent_check_main
from scripts.agent_check_lib.coverage_gate import _extract_untracked_py_diff, build_diff_cover_patch
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.gate_runner import build_gate_plan
from scripts.agent_check_lib.impact import (
    DEFAULT_ALWAYS_RUN_AUDITS,
    HUB_WIRING_SMOKE_TESTS,
    LIFESPAN_PG18_SMOKE_TESTS,
    select_impacted_targets,
)
from scripts.agent_check_lib.receipts import compute_worktree_digest, write_receipt
from scripts.agent_check_lib.runner_exec import CommandResult
from scripts.agent_check_lib.stages import run_stage_full
from scripts.check_agent_rules import lint_agent_rules
from scripts.lint_agent_governance import lint_agent_governance
from scripts.lint_tests import run_ratchet
from scripts.lint_tests_lib.anti_padding import (
    count_test_assertion_signals,
    find_tautological_mock_tests,
)
from scripts.scout_pack import build_scout_pack

from scripts import ai_lint, audit_code, audit_tests

REPO_ROOT = Path(__file__).resolve().parents[3]


def _make_minimal_env(repo: Path) -> ToolchainEnv:
    (repo / ".venv" / "bin").mkdir(parents=True, exist_ok=True)
    for b in ("ruff", "mypy", "lint-imports"):
        (repo / ".venv" / "bin" / b).write_text("#!/bin/sh\n", encoding="utf-8")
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


def test_p2_5_ssot_overrides_propagate_to_gate_rules_governance_impact_ai_lint_scout_and_tests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "ssot_repo"
    (repo / "_bmad" / "custom").mkdir(parents=True)
    (repo / "scripts" / "agent_check_lib").mkdir(parents=True)
    (repo / "scripts" / "agent_check_lib" / "coverage_gate.py").write_text("#\n", encoding="utf-8")
    (repo / "packages" / "core" / "src" / "custom_hub").mkdir(parents=True)
    (repo / "packages" / "core" / "src" / "custom_hub" / "__init__.py").write_text(
        "", encoding="utf-8"
    )
    (repo / "packages" / "core" / "src" / "leaf.py").write_text("X = 1\n", encoding="utf-8")
    (repo / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\npythonpath = ["packages/core/src", "."]\n', encoding="utf-8"
    )
    (repo / "tests" / "unit").mkdir(parents=True)
    (repo / "tests" / "unit" / "test_leaf.py").write_text(
        "import custom_hub\nfrom unittest.mock import Mock\n"
        "def test_m():\n    a = Mock(); b = Mock(); c = Mock()\n    assert a is not b and c\n",
        encoding="utf-8",
    )
    (repo / "AGENTS.md").write_text("# ORCIA\n- [R-CORE-01] " + ("a" * 90) + "\n", encoding="utf-8")
    (repo / "docs" / "agent-playbooks").mkdir(parents=True)
    (repo / "docs" / "agent-playbooks" / "GOVERNANCE-SSOT.md").write_text(
        "diff-cover >= 85%, Tier-1 branches >= 90%\n", encoding="utf-8"
    )

    (repo / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        'stack = "python-ts"\n'
        "diff_cover_min = 85\n"
        "tier1_branch_min = 90.0\n"
        "max_story_files = 1\n"
        "max_mocks_per_test = 2\n"
        "max_agents_bytes = 50\n"
        "max_always_on_bytes = 80\n"
        'diff_excludes = ["custom_gen/**", "secret.lock"]\n'
        'barrel_hub_modules = ["custom_hub"]\n',
        encoding="utf-8",
    )

    env_info = _make_minimal_env(repo)
    xml_path = repo / ".agent_check" / "coverage.xml"
    xml_path.parent.mkdir(parents=True, exist_ok=True)
    xml_path.write_text("<coverage/>\n", encoding="utf-8")
    plan = build_gate_plan(
        env_info,
        profile="pre-merge",
        touched_files=["packages/core/src/leaf.py"],
        coverage_xml_path=xml_path,
    )
    dc_cmd = next(s.command for s in plan if s.name == "diff-cover")
    assert "--fail-under=85" in dc_cmd

    rule_errs = lint_agent_rules(repo)
    assert any("50 B" in e for e in rule_errs)
    assert any("80 B" in e for e in rule_errs)

    gov_errs = lint_agent_governance(repo)
    assert any("exceeds 50 B cap" in e for e in gov_errs)
    assert any("exceeds 80 B cap" in e for e in gov_errs)
    assert not any("contradicts" in e for e in gov_errs)

    imp_override = select_impacted_targets(
        repo, touched_files=["packages/core/src/custom_hub/__init__.py"]
    )
    assert "tests/unit/test_leaf.py" not in imp_override.python_tests

    # Omitting barrel_hub_modules falls back to defaults rather than custom_hub
    (repo / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        'stack = "python-ts"\n'
        "diff_cover_min = 85\n"
        "tier1_branch_min = 90.0\n"
        "max_story_files = 1\n"
        "max_mocks_per_test = 2\n"
        'diff_excludes = ["custom_gen/**", "secret.lock"]\n',
        encoding="utf-8",
    )
    imp_default = select_impacted_targets(
        repo, touched_files=["packages/core/src/custom_hub/__init__.py"]
    )
    assert "tests/unit/test_leaf.py" in imp_default.python_tests

    seen_cmds: list[list[str]] = []

    def fake_check_output(cmd: list[str], **_kw: object) -> str:
        seen_cmds.append(cmd)
        return "diff --git a/x.py b/x.py\n+1\n"

    monkeypatch.setattr(subprocess, "check_output", fake_check_output)
    assert ai_lint.get_git_diff(repo) is not None
    assert seen_cmds[0] == ["git", "diff", "--cached", "--", ".", ":!custom_gen/*", ":!secret.lock"]

    pack = build_scout_pack(
        repo,
        targets=["packages/core/src/leaf.py", "packages/core/src/custom_hub/__init__.py"],
        queries=[],
    )
    assert "`2/1` files (OVER CEILING)" in pack
    assert "Standard (diff-cover>=85%)" in pack

    ratchet_path = repo / "ratchet.json"
    ratchet_path.write_text(
        json.dumps(
            {
                "fake_sql_engine_files": [],
                "legacy_story_test_files": [],
                "mutmut_verified_consolidations": [],
                "redundancy_audit_exempt_files": [],
                "unguarded_routes_allowlist": [],
                "no_assertion_tests_allowlist": [],
                "over_mocked_tests_allowlist": [],
                "tautological_mock_tests_allowlist": [],
                "coverage_padding_allowlist": [],
                "e2e_wait_for_timeout_allowlist": [],
                "e2e_untracked_skip_allowlist": [],
            }
        ),
        encoding="utf-8",
    )
    rc_lint, lines = run_ratchet(repo, ratchet_path, strict=True, diff_text="")
    assert rc_lint == 1
    assert any("exceeds 2 mocks: tests/unit/test_leaf.py::test_m" in ln for ln in lines)


def test_p2_6_audit_code_defaults_to_cwd_not_parent(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert audit_code.parse_args([]).root_dir == "."
    parent_secret = tmp_path / "parent_only_canary.py"
    parent_secret.write_text("def parent_canary():\n    return 1\n", encoding="utf-8")
    child = tmp_path / "child_repo"
    child.mkdir()
    (child / "inside.py").write_text("def inside_fn():\n    return 2\n", encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "audit_code.py")],
        cwd=child,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "inside_fn" in proc.stdout
    assert "parent_only_canary" not in proc.stdout
    capsys.readouterr()


def test_p2_6_governance_lint_ignores_skills_checks_rules_and_passes_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "gov"
    (repo / ".agents" / "skills" / "upstream-skill").mkdir(parents=True)
    (repo / ".agents" / "rules").mkdir(parents=True)
    (repo / "_bmad" / "custom").mkdir(parents=True)
    (repo / "_bmad" / "scripts").mkdir(parents=True)
    (repo / "AGENTS.md").write_text("# ORCIA\n- [R-CORE-01] Ok\n", encoding="utf-8")
    (repo / "_bmad" / "config.toml").write_text(
        '[core]\nproject_name = "ORCIA"\n', encoding="utf-8"
    )
    (repo / "_bmad" / "custom" / "config.toml").write_text(
        '[core]\nproject_name = "ORCIA"\n', encoding="utf-8"
    )
    (repo / "_bmad" / "scripts" / "resolve_config.py").write_text("# stub\n", encoding="utf-8")
    (repo / ".agents" / "skills" / "upstream-skill" / "SKILL.md").write_text(
        "diff-cover >= 95%, --fail-under=95\n", encoding="utf-8"
    )
    (repo / ".agents" / "rules" / "ok.md").write_text("diff-cover >= 80%\n", encoding="utf-8")

    recorded_cmds: list[list[str]] = []

    def fake_run(cmd: list[str], **_kw: object) -> SimpleNamespace:
        recorded_cmds.append(cmd)
        return SimpleNamespace(returncode=0, stdout='{"ok": true, "errors": []}', stderr="")

    monkeypatch.setattr("scripts.lint_agent_governance.subprocess.run", fake_run)
    assert lint_agent_governance(repo) == []
    assert any(
        "--no-workspace" in cmd and "--root" in cmd and str(repo / ".agents" / "skills") in cmd
        for cmd in recorded_cmds
    )

    (repo / ".agents" / "rules" / "bad.md").write_text("--fail-under=85\n", encoding="utf-8")
    errs = lint_agent_governance(repo)
    assert any(".agents/rules/bad.md" in e and "85%" in e for e in errs)


def test_p2_6_stages_coverage_xml_guard_pg18_receipt_and_skip_docs_site(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "packages" / "orcia-core" / "src").mkdir(parents=True)
    (repo / "packages" / "orcia-core" / "src" / "m.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "tests" / "integration" / "api").mkdir(parents=True)
    (repo / "tests" / "integration" / "api" / "test_pg.py").write_text(
        "def test_pg(): assert True\n", encoding="utf-8"
    )
    (repo / "scripts").mkdir(parents=True)
    (repo / "scripts" / "check_implementation_docs.py").write_text("#\n", encoding="utf-8")
    (repo / "package.json").write_text('{"scripts": {"site:check": "echo ok"}}\n', encoding="utf-8")
    (repo / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
    env_info = _make_minimal_env(repo)

    digest = compute_worktree_digest(repo, env_info)
    write_receipt(repo, "full-unit", digest, summary="tests/unit")
    write_receipt(repo, "full-diff-cover", digest, summary="diff-cover>=80")
    write_receipt(repo, "full-vitest", digest, summary="0 pkg(s)")

    called_stages: list[str] = []

    def fake_pytest(_env: ToolchainEnv, *, stage: str, **_kw: object) -> tuple[int, str]:
        called_stages.append(stage)
        return 0, f"PASS [{stage}]"

    # Without .agent_check/coverage.xml, warm receipt must NOT skip unit/diff-cover/pg18
    dc_calls = 0

    def _write_cov_xml(*_args: object, **_kwargs: object) -> tuple[int, str]:
        nonlocal dc_calls
        dc_calls += 1
        cov_xml = repo / ".agent_check" / "coverage.xml"
        cov_xml.parent.mkdir(parents=True, exist_ok=True)
        cov_xml.write_text("<coverage/>\n", encoding="utf-8")
        return 0, "PASS [full-diff-cover]"

    with (
        patch("scripts.agent_check_lib.stages.build_diff_cover_patch", return_value=True),
        patch(
            "scripts.agent_check_lib.stages.resolve_impacted_pg18_tests",
            return_value=["tests/integration/api/test_pg.py"],
        ),
        patch("scripts.agent_check_lib.stages.run_pytest_suite", side_effect=fake_pytest),
        patch("scripts.agent_check_lib.stages.run_combined_diff_cover", side_effect=_write_cov_xml),
        patch(
            "scripts.agent_check_lib.stages._run_cmd", return_value=CommandResult(0, "", "")
        ) as run_mock,
    ):
        assert run_stage_full(env_info, no_skip=False, skip_docs_site=True) == 0
        assert "full-unit" in called_stages and "full-pg18" in called_stages
        assert dc_calls == 1 and run_mock.call_count == 0

        # Once coverage.xml + matching granular receipts exist, coupled bundle skips cleanly.
        called_stages.clear()
        assert run_stage_full(env_info, no_skip=False, skip_docs_site=True) == 0
        assert called_stages == ["full"]
        assert dc_calls == 1 and run_mock.call_count == 0

        # Tampered coverage.xml fails closed and re-runs full-unit + full-pg18.
        (repo / ".agent_check" / "coverage.xml").write_text("<coverage tampered='1'/>\n")
        called_stages.clear()
        assert run_stage_full(env_info, no_skip=False, skip_docs_site=True) == 0
        assert "full-unit" in called_stages and "full-pg18" in called_stages
        assert dc_calls == 2

    # Verify --skip-docs-site omits site-check and implementation-docs in gate --profile pre-merge
    plan_default = build_gate_plan(env_info, profile="pre-merge", touched_files=[])
    assert {"site-check", "implementation-docs"}.issubset({s.name for s in plan_default})
    plan_skipped = build_gate_plan(
        env_info, profile="pre-merge", touched_files=[], skip_docs_site=True
    )
    assert "site-check" not in {s.name for s in plan_skipped}
    assert "implementation-docs" not in {s.name for s in plan_skipped}
    with patch(
        "scripts.agent_check.run_deterministic_gates",
        return_value=SimpleNamespace(
            passed=True, profile="pre-merge", checks=[], verdict_path="v.json"
        ),
    ) as gate_mock:
        assert agent_check_main(["gate", "--profile", "pre-merge", "--skip-docs-site"]) == 0
        assert gate_mock.call_args.kwargs.get("skip_docs_site") is True


def test_p2_6_coverage_gate_untracked_diff_with_noprefix_and_impact_paths_exist(
    tmp_path: Path,
) -> None:
    repo = tmp_path / "git_noprefix"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "diff.noprefix", "true"], cwd=repo, check=True)
    (repo / "scripts").mkdir()
    (repo / "scripts" / "new_mod.py").write_text("def f():\n    return 1\n", encoding="utf-8")

    diff_text = _extract_untracked_py_diff(repo, "scripts/new_mod.py")
    assert "diff --git a/scripts/new_mod.py b/scripts/new_mod.py" in diff_text
    assert "+++ b/scripts/new_mod.py" in diff_text

    patch_out = repo / "out.patch"
    assert build_diff_cover_patch(repo, out_path=patch_out) is True
    assert "+++ b/scripts/new_mod.py" in patch_out.read_text(encoding="utf-8")

    for rel in (*HUB_WIRING_SMOKE_TESTS, *LIFESPAN_PG18_SMOKE_TESTS, *DEFAULT_ALWAYS_RUN_AUDITS):
        assert (REPO_ROOT / rel).is_file(), f"Missing impact test path: {rel}"


def test_p2_6_audit_tests_and_anti_padding_share_ast_signal_logic(tmp_path: Path) -> None:
    repo = tmp_path / "ast_repo"
    (repo / "tests" / "unit").mkdir(parents=True)
    test_file = repo / "tests" / "unit" / "test_signals.py"
    test_file.write_text(
        "from unittest.mock import Mock, patch\n"
        "def test_empty():\n    x = 1\n"
        "def test_weak():\n    x = 1\n    assert x is not None\n"
        "def test_tautological():\n"
        "    a, b, c = Mock(), Mock(), Mock()\n"
        "    with patch('os.getcwd'):\n"
        "        a.assert_called_once()\n",
        encoding="utf-8",
    )

    tree = ast.parse(test_file.read_text(encoding="utf-8"))
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}

    m_empty = audit_tests.analyze_test_function(
        funcs["test_empty"], "test_signals.py", None, 3, 2.0
    )
    m_weak = audit_tests.analyze_test_function(funcs["test_weak"], "test_signals.py", None, 3, 2.0)
    m_taut = audit_tests.analyze_test_function(
        funcs["test_tautological"], "test_signals.py", None, 3, 2.0
    )
    assert "NO_ASSERTION" in m_empty.flags
    assert "WEAK_ASSERTION_ONLY" in m_weak.flags
    assert "TAUTOLOGICAL_MOCK_TEST" in m_taut.flags
    assert count_test_assertion_signals(funcs["test_tautological"]) == (4, 0, 0, 1)
    assert find_tautological_mock_tests(repo) == ["tests/unit/test_signals.py::test_tautological"]


def test_wave3_req06_07_10_11_governance_and_strategy_sync() -> None:
    build_txt = (REPO_ROOT / "_bmad" / "custom" / "bmad-build.toml").read_text(encoding="utf-8")
    ssot_txt = (REPO_ROOT / "docs" / "agent-playbooks" / "GOVERNANCE-SSOT.md").read_text("utf-8")
    strat_txt = (REPO_ROOT / "docs" / "strategy" / "strategie-agentique-hybride.md").read_text(
        encoding="utf-8"
    )
    for tok in ("220k", "65", "Q-08b", "0.35M WtU", "< 60k", "exit_plan_mode", "phase0", "fmt-fix"):
        assert tok in build_txt and tok in ssot_txt and tok in strat_txt
    for tok in (
        "compute_code_digest",
        "compute_docs_digest",
        "--reuse-fast-verdict",
        "cliff_excess_wtu",
        "--project-id",
        "diff-<short_sha>-signatures.md",
        "pre-merge-fast",
        "deep <= 7%",
    ):
        assert tok in strat_txt
