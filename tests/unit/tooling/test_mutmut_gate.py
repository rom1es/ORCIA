"""Unit tests for `mutmut_pytest_plugin` and fail-closed `mutmut_gate`."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from scripts.agent_check_lib import mutmut_gate
from scripts.agent_check_lib.mutmut_gate import (
    MutmutSummary,
    evaluate_mutmut_gate,
    execute_mutmut_gate,
    main,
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


def _init_fake_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / ".venv" / "bin").mkdir(parents=True)
    (repo / ".venv" / "bin" / "python").write_text("", encoding="utf-8")
    (repo / ".venv" / "bin" / "mutmut").write_text("", encoding="utf-8")
    (repo / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    for rel in (
        "packages/orcia-core",
        "packages/orcia-connectors",
        "apps/api",
        "apps/worker",
    ):
        (repo / rel / "src").mkdir(parents=True)
        (repo / rel / "pyproject.toml").write_text(
            f"[project]\nname='{Path(rel).name}'\n", encoding="utf-8"
        )
    for test_rel in ("tests/unit/test_a.py", "tests/security/test_b.py"):
        test_file = repo / test_rel
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    return repo


def test_run_mutmut_gate_ephemeral_workspace_and_cleanup(tmp_path: Path) -> None:
    repo = _init_fake_repo(tmp_path)
    api_pyproject = repo / "apps" / "api" / "pyproject.toml"
    original_toml = api_pyproject.read_text(encoding="utf-8")
    observed_cwds: list[Path] = []
    captured_cfg: dict[str, object] = {}

    def fake_run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        observed_cwds.append(cwd)
        if cmd[1] == "run":
            assert cwd.parent == (repo / ".agent_check" / "tmp").resolve()
            assert cwd.name.startswith("mutmut-")
            assert (cwd / "src").is_symlink()
            assert (cwd / "src").resolve() == (repo / "apps" / "api" / "src").resolve()
            captured_cfg.update(tomllib.loads((cwd / "pyproject.toml").read_text(encoding="utf-8")))
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="m1: killed\nm2: survived\n", stderr="")

    rc = run_mutmut_gate(
        repo,
        package_dir="apps/api",
        only_mutate=["apps/api/src/orcia_api/mod_a.py", "src/orcia_api/mod_b.py"],
        test_paths=["tests/unit/test_a.py", "tests/security/test_b.py"],
        run_cmd_fn=fake_run,
    )
    assert rc == 0
    assert api_pyproject.read_text(encoding="utf-8") == original_toml
    assert len(observed_cwds) == 2 and not observed_cwds[0].exists()

    mutmut_cfg = captured_cfg["tool"]["mutmut"]  # type: ignore[index]
    assert mutmut_cfg["source_paths"] == ["src"]
    assert mutmut_cfg["only_mutate"] == ["src/orcia_api/mod_a.py", "src/orcia_api/mod_b.py"]
    assert mutmut_cfg["also_copy"] == []
    assert mutmut_cfg["max_stack_depth"] == 8
    assert mutmut_cfg["mutate_only_covered_lines"] is True

    cli_args = mutmut_cfg["pytest_add_cli_args"]
    pythonpath_arg = next(a for a in cli_args if a.startswith("pythonpath="))
    pp_entries = pythonpath_arg.removeprefix("pythonpath=").split(" ")
    assert pp_entries[0] == str(observed_cwds[0] / "mutants" / "src")
    assert "apps/api/src" not in pp_entries
    assert pp_entries[1:] == [
        "packages/orcia-core/src",
        "packages/orcia-connectors/src",
        "apps/worker/src",
        ".",
    ]
    mutants_dir = observed_cwds[0] / "mutants"
    assert mutmut_cfg["pytest_add_cli_args_test_selection"] == [
        os.path.relpath(repo / "tests/unit/test_a.py", mutants_dir),
        os.path.relpath(repo / "tests/security/test_b.py", mutants_dir),
    ]


def test_run_mutmut_gate_survivor_report_and_baseline_diff(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = _init_fake_repo(tmp_path)
    baseline_path = repo / ".agent_check" / "tmp" / "baseline.json"
    survivor_out = repo / ".agent_check" / "tmp" / "after.json"

    def fake_baseline_run(cmd: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        if cmd[1] == "run":
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            cmd, 0, stdout="m1: killed\nm2: survived\nm3: survived\n", stderr=""
        )

    assert (
        run_mutmut_gate(
            repo,
            package_dir="apps/api",
            only_mutate=["src/orcia_api/mod_a.py"],
            test_paths=["tests/unit/test_a.py"],
            write_survivors=baseline_path,
            run_cmd_fn=fake_baseline_run,
        )
        == 0
    )
    payload = json.loads(baseline_path.read_text(encoding="utf-8"))
    assert payload == {
        "package": "apps/api",
        "only_mutate": ["src/orcia_api/mod_a.py"],
        "test_paths": ["tests/unit/test_a.py"],
        "killed": 1,
        "survived": 2,
        "suspicious": 0,
        "score_percent": 33.33,
        "survivors": ["m2", "m3"],
    }

    def fake_subset_run(cmd: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        if cmd[1] == "run":
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="m1: killed\nm2: survived\n", stderr="")

    assert (
        run_mutmut_gate(
            repo,
            package_dir="apps/api",
            only_mutate=["src/orcia_api/mod_a.py"],
            test_paths=["tests/unit/test_a.py"],
            baseline_survivors=baseline_path,
            write_survivors=survivor_out,
            run_cmd_fn=fake_subset_run,
        )
        == 0
    )
    assert json.loads(survivor_out.read_text(encoding="utf-8"))["survivors"] == ["m2"]

    def fake_regression_run(cmd: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        if cmd[1] == "run":
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            cmd,
            0,
            stdout="m1: killed\nm2: survived\nm3: survived\nm4: survived\n",
            stderr="",
        )

    rc_fail = run_mutmut_gate(
        repo,
        package_dir="apps/api",
        only_mutate=["src/orcia_api/mod_a.py"],
        test_paths=["tests/unit/test_a.py"],
        baseline_survivors=baseline_path,
        run_cmd_fn=fake_regression_run,
    )
    out = capsys.readouterr().out
    assert rc_fail == 1
    assert "new surviving mutants > 0 (1): m4" in out


def test_run_mutmut_gate_rejects_missing_or_invalid_baseline_and_wires_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = _init_fake_repo(tmp_path)
    missing = repo / "missing.json"
    assert run_mutmut_gate(repo, package_dir="apps/api", baseline_survivors=missing) == 2
    assert "baseline survivors file not found" in capsys.readouterr().out

    bad_json = repo / "bad.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    assert run_mutmut_gate(repo, package_dir="apps/api", baseline_survivors=bad_json) == 2
    assert "invalid baseline survivors JSON" in capsys.readouterr().out

    bad_schema = repo / "bad_schema.json"
    bad_schema.write_text('{"survivors": "not-a-list"}', encoding="utf-8")
    assert run_mutmut_gate(repo, package_dir="apps/api", baseline_survivors=bad_schema) == 2
    assert "invalid baseline survivors schema" in capsys.readouterr().out

    captured: dict[str, object] = {}

    def fake_gate(repo_root: Path, **kwargs: object) -> int:
        captured["repo_root"] = repo_root
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(mutmut_gate, "resolve_repo_root", lambda: repo)
    monkeypatch.setattr(mutmut_gate, "run_mutmut_gate", fake_gate)
    rc = main(
        [
            "--package",
            "packages/orcia-core",
            "--only-mutate",
            "src/orcia_core/a.py",
            "--only-mutate",
            "src/orcia_core/b.py",
            "--test-path",
            "tests/unit/test_a.py",
            "--write-survivors",
            "out.json",
            "--baseline-survivors",
            "base.json",
        ]
    )
    assert rc == 0
    assert captured["package_dir"] == "packages/orcia-core"
    assert captured["only_mutate"] == ["src/orcia_core/a.py", "src/orcia_core/b.py"]
    assert captured["test_paths"] == ["tests/unit/test_a.py"]
    assert captured["write_survivors"] == Path("out.json")
    assert captured["baseline_survivors"] == Path("base.json")


def _never_run(cmd: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
    raise AssertionError(f"mutmut should not execute: {cmd}")


def test_run_mutmut_gate_rejects_invalid_test_paths_and_incomplete_scope(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = _init_fake_repo(tmp_path)
    cases: list[tuple[list[str] | None, list[str] | None, str]] = [
        (["src/orcia_api/mod_a.py"], [""], "invalid test_path"),
        (["src/orcia_api/mod_a.py"], ["  "], "invalid test_path"),
        (["src/orcia_api/mod_a.py"], ["tests/unit/nonexistent.py"], "invalid test_path"),
        (["src/orcia_api/mod_a.py"], None, "missing mutmut scope"),
        (None, ["tests/unit/test_a.py"], "missing mutmut scope"),
    ]
    for only_mutate, test_paths, expected in cases:
        rc = run_mutmut_gate(
            repo,
            package_dir="apps/api",
            only_mutate=only_mutate,
            test_paths=test_paths,
            run_cmd_fn=_never_run,
        )
        assert rc == 2
        assert expected in capsys.readouterr().out


def test_run_mutmut_gate_rejects_mismatched_baseline_metadata(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = _init_fake_repo(tmp_path)
    cases = [
        ("apps/worker", ["src/orcia_api/mod_a.py"], "package mismatch"),
        ("apps/api", ["src/orcia_api/other.py"], "only_mutate mismatch"),
    ]
    for idx, (pkg, om, expected) in enumerate(cases):
        baseline = repo / f"bad_{idx}.json"
        baseline.write_text(
            json.dumps({"package": pkg, "only_mutate": om, "survivors": []}),
            encoding="utf-8",
        )
        rc = run_mutmut_gate(
            repo,
            package_dir="apps/api",
            only_mutate=["src/orcia_api/mod_a.py"],
            test_paths=["tests/unit/test_a.py"],
            baseline_survivors=baseline,
            run_cmd_fn=_never_run,
        )
        assert rc == 2
        assert expected in capsys.readouterr().out


@pytest.mark.story("AD17-08")
def test_execute_mutmut_gate_synthetic_surviving_mutant_subprocess_end_to_end(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Zero-mock end-to-end synthetic surviving-mutant rejection and kill verification."""
    repo = _init_fake_repo(tmp_path)
    monkeypatch.delenv("ORCIA_VENV", raising=False)
    mod_file = repo / "packages" / "orcia-core" / "src" / "orcia_core" / "synth_guard.py"
    mod_file.parent.mkdir(parents=True, exist_ok=True)
    mod_file.write_text(
        "def is_allowed(flag: bool, count: int) -> bool:\n"
        "    if not flag:\n"
        "        return False\n"
        "    return count > 0\n",
        encoding="utf-8",
    )
    test_file = repo / "tests" / "unit" / "test_synth_guard.py"
    test_file.write_text(
        "def test_flag_and_positive(is_allowed):\n"
        "    assert is_allowed(False, 1) is False\n"
        "    assert is_allowed(True, 1) is True\n",
        encoding="utf-8",
    )

    shim_code = f"""#!{sys.executable}
import sys, tomllib
from pathlib import Path

cwd = Path.cwd()
mutants_dir = cwd / "mutants"
mutants_dir.mkdir(exist_ok=True)
results_file = mutants_dir / "results.txt"
if sys.argv[1] == "results":
    print(results_file.read_text(encoding="utf-8"), end="")
    raise SystemExit(0)

cfg = tomllib.loads((cwd / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["mutmut"]
src_text = (cwd / cfg["only_mutate"][0]).read_text(encoding="utf-8")
sel_rel = cfg["pytest_add_cli_args_test_selection"][0]
test_text = (mutants_dir / sel_rel).resolve().read_text(encoding="utf-8")

def run_variant(code: str) -> bool:
    mod_ns: dict[str, object] = {{}}
    exec(compile(code, "synth_guard.py", "exec"), mod_ns)
    test_ns: dict[str, object] = {{}}
    exec(compile(test_text, "test_synth_guard.py", "exec"), test_ns)
    try:
        for name, fn in test_ns.items():
            if name.startswith("test_") and callable(fn):
                fn(mod_ns["is_allowed"])
        return True
    except AssertionError:
        return False

assert run_variant(src_text), "original must pass"
m1 = src_text.replace("return False", "return True", 1)
m2 = src_text.replace("count > 0", "count >= 0", 1)
variants = [
    ("orcia_core.synth_guard.x_is_allowed__mutmut_1", m1),
    ("orcia_core.synth_guard.x_is_allowed__mutmut_2", m2),
]
lines = [f"{{name}}: {{'survived' if run_variant(body) else 'killed'}}" for name, body in variants]
results_file.write_text("\\n".join(lines) + "\\n", encoding="utf-8")
"""
    mutmut_exe = repo / ".venv" / "bin" / "mutmut"
    mutmut_exe.write_text(shim_code, encoding="utf-8")
    mutmut_exe.chmod(0o755)

    empty_baseline = repo / "baseline.json"
    empty_baseline.write_text(
        json.dumps(
            {
                "package": "packages/orcia-core",
                "only_mutate": ["src/orcia_core/synth_guard.py"],
                "survivors": [],
            }
        ),
        encoding="utf-8",
    )

    res_fail = execute_mutmut_gate(
        repo,
        package_dir="packages/orcia-core",
        only_mutate=["packages/orcia-core/src/orcia_core/synth_guard.py"],
        test_paths=["tests/unit/test_synth_guard.py"],
        min_score=75.0,
    )
    assert res_fail.exit_code == 1 and res_fail.passed is False
    assert res_fail.summary.killed == 1 and res_fail.summary.survived == 1
    assert res_fail.survivors == ["orcia_core.synth_guard.x_is_allowed__mutmut_2"]
    assert any("50.0% < required 75.0%" in r for r in res_fail.reasons)
    assert list((repo / ".agent_check" / "tmp").glob("mutmut-*")) == []
    assert not (repo / "packages" / "orcia-core" / "mutants").exists()

    rc_base = run_mutmut_gate(
        repo,
        package_dir="packages/orcia-core",
        only_mutate=["src/orcia_core/synth_guard.py"],
        test_paths=["tests/unit/test_synth_guard.py"],
        baseline_survivors=empty_baseline,
    )
    assert rc_base == 1
    assert "orcia_core.synth_guard.x_is_allowed__mutmut_2" in capsys.readouterr().out
    assert list((repo / ".agent_check" / "tmp").glob("mutmut-*")) == []

    # Strengthen test to kill mutant_2 -> passes min_score=75.0 and empty baseline
    test_file.write_text(
        "def test_flag_and_boundary(is_allowed):\n"
        "    assert is_allowed(False, 1) is False\n"
        "    assert is_allowed(True, 1) is True\n"
        "    assert is_allowed(True, 0) is False\n",
        encoding="utf-8",
    )
    res_pass = execute_mutmut_gate(
        repo,
        package_dir="packages/orcia-core",
        only_mutate=["src/orcia_core/synth_guard.py"],
        test_paths=["tests/unit/test_synth_guard.py"],
        baseline_survivors=empty_baseline,
        min_score=75.0,
    )
    assert res_pass.exit_code == 0 and res_pass.passed is True
    assert res_pass.summary.killed == 2 and res_pass.summary.survived == 0
    assert res_pass.survivors == [] and res_pass.new_survivors == []
    assert list((repo / ".agent_check" / "tmp").glob("mutmut-*")) == []
    assert not (repo / "packages" / "orcia-core" / "mutants").exists()
