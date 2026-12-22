"""Unit tests for `budgets.py` & `agent_check.py` CI per-test budget cap overrides."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import scripts.agent_check as agent_check
import scripts.agent_check_lib.budgets as budgets
from scripts.agent_check_lib.budgets import (
    BUDGET_MAX_UNIT_TEST_ENV,
    check_raw_suite_budget,
    load_budget_config,
    parse_slow_unit_tests,
    run_stage_budget,
)
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.runner_exec import CommandResult


def _init_budget_repo(tmp_path: Path) -> None:
    (tmp_path / "scripts").mkdir(parents=True, exist_ok=True)
    cfg = {
        "raw_suite_budgets_s": {"tests/unit": 120.0, "evals_security_contract": 45.0},
        "max_unit_test_duration_s": 1.0,
        "slow_unit_test_allowlist": [],
    }
    (tmp_path / "scripts" / "test_budgets.json").write_text(json.dumps(cfg), encoding="utf-8")


def test_budget_override_precedence_cli_gt_env_gt_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _init_budget_repo(tmp_path)
    monkeypatch.delenv(BUDGET_MAX_UNIT_TEST_ENV, raising=False)
    assert load_budget_config(tmp_path).max_unit_test_s == 1.0
    monkeypatch.setenv(BUDGET_MAX_UNIT_TEST_ENV, "2.5")
    assert load_budget_config(tmp_path).max_unit_test_s == 2.5
    cfg = load_budget_config(tmp_path, max_unit_test_s_override=3.25)
    assert cfg.max_unit_test_s == 3.25
    assert check_raw_suite_budget("tests/unit", 10.0, config=cfg)[0] is True
    assert check_raw_suite_budget("tests/unit", 125.0, config=cfg)[0] is False


@pytest.mark.parametrize("bad_env", ["0", "-1.5", "not-a-number", "nan", "inf"])
def test_budget_rejects_invalid_env_override_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_env: str
) -> None:
    _init_budget_repo(tmp_path)
    monkeypatch.setenv(BUDGET_MAX_UNIT_TEST_ENV, bad_env)
    with pytest.raises(ValueError, match=BUDGET_MAX_UNIT_TEST_ENV):
        load_budget_config(tmp_path)


@pytest.mark.parametrize("bad_cli", [0.0, -0.5, float("nan"), float("inf")])
def test_budget_cli_rejects_non_positive_or_non_finite_override(
    capsys: pytest.CaptureFixture[str], bad_cli: float
) -> None:
    rc = agent_check.main(["budget", "--max-unit-test-s", str(bad_cli)])
    assert rc == 1
    assert "FAIL [agent_check]:" in capsys.readouterr().err


def test_budget_cli_forwards_max_unit_test_s_and_junit_filtering(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: list[float | None] = []

    def _fake_run(_env: object, *, max_unit_test_s: float | None = None) -> int:
        captured.append(max_unit_test_s)
        return 0

    monkeypatch.setattr(agent_check, "run_stage_budget", _fake_run)
    assert agent_check.main(["budget", "--max-unit-test-s", "2.5"]) == 0
    assert captured == [2.5]
    junit = tmp_path / "junit.xml"
    junit.write_text(
        '<testsuite><testcase classname="tests.unit.a" name="test_ok" time="1.80"/>'
        '<testcase classname="tests.unit.a" name="test_too_slow" time="2.80"/></testsuite>',
        encoding="utf-8",
    )
    assert parse_slow_unit_tests(junit, max_duration_s=2.5) == [
        ("tests.unit.a::test_too_slow", 2.8)
    ]


def test_run_stage_budget_enforces_default_and_override_slow_unit_test_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _init_budget_repo(tmp_path)
    monkeypatch.delenv(BUDGET_MAX_UNIT_TEST_ENV, raising=False)

    def _fake_run_cmd(
        cmd: list[str], cwd: Path, env: dict[str, str], *, timeout_s: float = 300.0
    ) -> CommandResult:
        _ = cwd, env, timeout_s
        for arg in cmd:
            if arg.startswith("--junitxml="):
                Path(arg.split("=", 1)[1]).write_text(
                    '<testsuite><testcase classname="tests.unit.a" '
                    'name="test_slow" time="1.80"/></testsuite>',
                    encoding="utf-8",
                )
        return CommandResult(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(budgets, "run_cmd", _fake_run_cmd)
    env_info = ToolchainEnv(
        repo_root=tmp_path,
        venv_dir=tmp_path / ".venv",
        python_bin=tmp_path / ".venv" / "bin" / "python",
        ruff_bin=tmp_path / ".venv" / "bin" / "ruff",
        mypy_bin=tmp_path / ".venv" / "bin" / "mypy",
        lint_imports_bin=tmp_path / ".venv" / "bin" / "lint-imports",
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(tmp_path),
    )
    assert run_stage_budget(env_info, max_unit_test_s=2.5) == 0
    assert run_stage_budget(env_info) == 1


def test_budget_scoped_tooling_unit_test_cap_and_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    assert load_budget_config(repo_root).max_tooling_unit_test_s == 2.5

    (tmp_path / "scripts").mkdir(parents=True, exist_ok=True)
    cfg_path = tmp_path / "scripts" / "test_budgets.json"
    cfg_path.write_text(
        json.dumps(
            {
                "raw_suite_budgets_s": {"tests/unit": 120.0, "evals_security_contract": 45.0},
                "max_unit_test_duration_s": 1.0,
                "max_tooling_unit_test_duration_s": 2.5,
                "slow_unit_test_allowlist": [],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.delenv(BUDGET_MAX_UNIT_TEST_ENV, raising=False)
    loaded = load_budget_config(tmp_path)
    assert loaded.max_unit_test_s == 1.0
    assert loaded.max_tooling_unit_test_s == 2.5

    # Precedence: max(max_unit_test_s, tooling_max_duration_s)
    junit = tmp_path / "scoped.xml"
    junit.write_text(
        "<testsuite>"
        '<testcase classname="tests.unit.tooling.test_a" name="test_tool_ok" time="1.45"/>'
        '<testcase classname="tests.unit.tooling.test_a" name="test_tool_slow" time="2.60"/>'
        '<testcase classname="tests.unit.tooling_fake.test_b" name="test_prefix" time="1.02"/>'
        '<testcase classname="tests.unit.core.test_c" name="test_core_slow" time="1.02"/>'
        "</testsuite>",
        encoding="utf-8",
    )
    assert parse_slow_unit_tests(junit, max_duration_s=1.0, tooling_max_duration_s=2.5) == [
        ("tests.unit.tooling.test_a::test_tool_slow", 2.6),
        ("tests.unit.core.test_c::test_core_slow", 1.02),
        ("tests.unit.tooling_fake.test_b::test_prefix", 1.02),
    ]
    assert parse_slow_unit_tests(junit, max_duration_s=3.0, tooling_max_duration_s=2.5) == []

    # Invalid tooling cap values raise ValueError
    for bad in (0, -1.0, "nan", "inf", True, "bad"):
        cfg_path.write_text(
            json.dumps(
                {
                    "raw_suite_budgets_s": {"tests/unit": 120.0, "evals_security_contract": 45.0},
                    "max_unit_test_duration_s": 1.0,
                    "max_tooling_unit_test_duration_s": bad,
                    "slow_unit_test_allowlist": [],
                }
            ),
            encoding="utf-8",
        )
        with pytest.raises(ValueError, match="max_tooling_unit_test_duration_s"):
            load_budget_config(tmp_path)
    with pytest.raises(ValueError, match="tooling_max_duration_s"):
        parse_slow_unit_tests(junit, max_duration_s=1.0, tooling_max_duration_s=0.0)

    # End-to-end run_stage_budget: tooling 1.45s passes while core 1.02s fails
    cfg_path.write_text(
        json.dumps(
            {
                "raw_suite_budgets_s": {"tests/unit": 120.0, "evals_security_contract": 45.0},
                "max_unit_test_duration_s": 1.0,
                "max_tooling_unit_test_duration_s": 2.5,
                "slow_unit_test_allowlist": [],
            }
        ),
        encoding="utf-8",
    )
    xml_body = [
        '<testsuite><testcase classname="tests.unit.tooling.test_t" name="test_ok" time="1.45"/>'
        "</testsuite>"
    ]

    def _fake_cmd(
        cmd: list[str], cwd: Path, env: dict[str, str], *, timeout_s: float = 300.0
    ) -> CommandResult:
        _ = cwd, env, timeout_s
        for arg in cmd:
            if arg.startswith("--junitxml="):
                Path(arg.split("=", 1)[1]).write_text(xml_body[0], encoding="utf-8")
        return CommandResult(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(budgets, "run_cmd", _fake_cmd)
    env_info = ToolchainEnv(
        repo_root=tmp_path,
        venv_dir=tmp_path / ".venv",
        python_bin=tmp_path / ".venv" / "bin" / "python",
        ruff_bin=tmp_path / ".venv" / "bin" / "ruff",
        mypy_bin=tmp_path / ".venv" / "bin" / "mypy",
        lint_imports_bin=tmp_path / ".venv" / "bin" / "lint-imports",
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(tmp_path),
    )
    assert run_stage_budget(env_info) == 0
    xml_body[0] = (
        '<testsuite><testcase classname="tests.unit.core.test_c" name="test_slow" time="1.02"/>'
        "</testsuite>"
    )
    assert run_stage_budget(env_info) == 1


def test_run_stage_budget_strips_max_unit_test_env_from_subprocess_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _init_budget_repo(tmp_path)
    monkeypatch.setenv(BUDGET_MAX_UNIT_TEST_ENV, "2.5")
    monkeypatch.setenv("ORCIA_BUDGET_TEST_KEEP", "1")
    captured_envs: list[dict[str, str]] = []

    def _fake_run_cmd(
        cmd: list[str], cwd: Path, env: dict[str, str], *, timeout_s: float = 300.0
    ) -> CommandResult:
        _ = cwd, timeout_s
        captured_envs.append(dict(env))
        for arg in cmd:
            if arg.startswith("--junitxml="):
                Path(arg.split("=", 1)[1]).write_text(
                    '<testsuite><testcase classname="tests.unit.a" '
                    'name="test_slow" time="1.80"/></testsuite>',
                    encoding="utf-8",
                )
        return CommandResult(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(budgets, "run_cmd", _fake_run_cmd)
    env_info = ToolchainEnv(
        repo_root=tmp_path,
        venv_dir=tmp_path / ".venv",
        python_bin=tmp_path / ".venv" / "bin" / "python",
        ruff_bin=tmp_path / ".venv" / "bin" / "ruff",
        mypy_bin=tmp_path / ".venv" / "bin" / "mypy",
        lint_imports_bin=tmp_path / ".venv" / "bin" / "lint-imports",
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(tmp_path),
    )
    rc = run_stage_budget(env_info)
    assert rc == 0
    assert len(captured_envs) == 2
    assert all(BUDGET_MAX_UNIT_TEST_ENV not in env for env in captured_envs)
    assert all(env.get("ORCIA_BUDGET_TEST_KEEP") == "1" for env in captured_envs)
    assert os.environ.get(BUDGET_MAX_UNIT_TEST_ENV) == "2.5"
