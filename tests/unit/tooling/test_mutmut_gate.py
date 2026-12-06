"""Unit tests for `mutmut_pytest_plugin` and fail-closed `mutmut_gate`."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from scripts.agent_check_lib.mutmut_gate import (
    MutmutSummary,
    evaluate_mutmut_gate,
    parse_mutmut_results,
    run_mutmut_gate,
)
from scripts.agent_check_lib.mutmut_pytest_plugin import pytest_load_initial_conftests


def test_mutmut_pytest_plugin_rewrites_repo_relative_nodeids(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "repo"
    mutants_dir = repo / "apps" / "api" / "mutants"
    mutants_dir.mkdir(parents=True)
    test_file = repo / "tests" / "unit" / "test_sample.py"
    test_file.parent.mkdir(parents=True)
    test_file.write_text("def test_ok():\n    assert True\n", encoding="utf-8")

    monkeypatch.chdir(mutants_dir)
    args = [
        "--rootdir=.",
        "--tb=native",
        "-x",
        "-q",
        "tests/unit/test_sample.py::test_ok",
        "-c",
        "../../../pyproject.toml",
        "--rootdir=../../..",
        "-p",
        "scripts.agent_check_lib.mutmut_pytest_plugin",
    ]
    pytest_load_initial_conftests(None, None, args)

    expected_rel = os.path.relpath(test_file, mutants_dir)
    assert args[4] == f"{expected_rel}::test_ok"
    assert args[6] == "../../../pyproject.toml"
    assert args[9] == "scripts.agent_check_lib.mutmut_pytest_plugin"


def test_parse_mutmut_results_and_fail_closed_gate() -> None:
    raw = "\n".join(
        [
            "mod.x_mutmut_1: killed",
            "mod.x_mutmut_2: survived",
            "mod.x_mutmut_3: suspicious",
            "mod.x_mutmut_4: timeout",
            "mod.x_mutmut_5: no tests",
            "mod.x_mutmut_6: not checked",
            "mod.x_mutmut_7: unexpected_status",
        ]
    )
    summary = parse_mutmut_results(raw)
    assert summary.killed == 1
    assert summary.survived == 1
    assert summary.suspicious == 2
    assert summary.timeout == 1
    assert summary.no_tests == 1
    assert summary.not_checked == 1
    assert summary.evaluated == 2
    assert summary.score_percent == pytest.approx(50.0)

    ok_suspicious, reasons_suspicious = evaluate_mutmut_gate(summary)
    assert ok_suspicious is False
    assert any("suspicious mutants > 0" in r for r in reasons_suspicious)

    ok_zero, reasons_zero = evaluate_mutmut_gate(MutmutSummary(no_tests=5))
    assert ok_zero is False
    assert any("killed + survived == 0" in r for r in reasons_zero)

    ok_score, reasons_score = evaluate_mutmut_gate(
        MutmutSummary(killed=3, survived=2),
        min_score=75.0,
    )
    assert ok_score is False
    assert any("60.0% < required 75.0%" in r for r in reasons_score)

    ok_pass, reasons_pass = evaluate_mutmut_gate(
        MutmutSummary(killed=4, survived=1),
        min_score=75.0,
    )
    assert ok_pass is True
    assert reasons_pass == []


def test_run_mutmut_gate_rejects_suspicious_and_cleans_mutants_dir(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = tmp_path / "repo"
    (repo / ".venv" / "bin").mkdir(parents=True)
    (repo / ".venv" / "bin" / "python").write_text("", encoding="utf-8")
    (repo / ".venv" / "bin" / "mutmut").write_text("", encoding="utf-8")
    pkg = repo / "apps" / "api"
    pkg.mkdir(parents=True)
    (pkg / "pyproject.toml").write_text("[project]\nname='api'\n", encoding="utf-8")
    mutants_dir = pkg / "mutants"
    mutants_dir.mkdir()
    (mutants_dir / "stale.txt").write_text("stale", encoding="utf-8")

    def fake_run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        assert cwd == pkg.resolve()
        if cmd[1] == "run":
            (cwd / "mutants").mkdir(exist_ok=True)
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            cmd,
            0,
            stdout="m1: killed\nm2: suspicious\n",
            stderr="",
        )

    rc = run_mutmut_gate(repo, package_dir="apps/api", run_cmd_fn=fake_run)
    out = capsys.readouterr().out
    assert rc == 1
    assert "FAIL [mutmut:apps/api]" in out
    assert "suspicious mutants > 0 (1)" in out
    assert not mutants_dir.exists()
