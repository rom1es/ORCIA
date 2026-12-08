"""Unit tests for `mutmut_batch` and strict `exit 2` validation guards."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from scripts.agent_check_lib import mutmut_gate
from scripts.agent_check_lib.mutmut_batch import run_mutmut_batch
from scripts.agent_check_lib.mutmut_gate import main, run_mutmut_gate


def _init_repo(tmp_path: Path) -> Path:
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
    for test_rel in ("tests/unit/test_a.py", "tests/unit/test_b.py"):
        tf = repo / test_rel
        tf.parent.mkdir(parents=True, exist_ok=True)
        tf.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    return repo


def _write_json(path: Path, data: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _never_run(cmd: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
    raise AssertionError(f"mutmut should not execute: {cmd}")


def test_batch_execution_consolidated_markdown_and_json_schema(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = _init_repo(tmp_path)
    base_api = _write_json(
        repo / ".agent_check" / "tmp" / "api_base.json",
        {"package": "apps/api", "only_mutate": ["src/orcia_api/mod_a.py"], "survivors": ["m2"]},
    )
    assert base_api.is_file()
    manifest = _write_json(
        repo / "manifest.json",
        {
            "story_id": "manifest-id",
            "targets": [
                {
                    "package": "apps/api",
                    "only_mutate": ["apps/api/src/orcia_api/mod_a.py"],
                    "test_selection": ["tests/unit/test_a.py"],
                    "baseline_path": ".agent_check/tmp/api_base.json",
                    "min_score": 50.0,
                    "max_children": 2,
                },
                {
                    "package": "packages/orcia-core",
                    "only_mutate": ["src/orcia_core/core_a.py"],
                    "test_selection": ["tests/unit/test_b.py"],
                },
            ],
        },
    )

    executed_cmds: list[list[str]] = []

    def fake_run(cmd: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        executed_cmds.append(cmd)
        if cmd[1] == "run":
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        if len(executed_cmds) <= 2:
            return subprocess.CompletedProcess(
                cmd, 0, stdout="m1: killed\nm2: survived\n", stderr=""
            )
        return subprocess.CompletedProcess(
            cmd, 0, stdout="c1: killed\nc2: killed\nc3: killed\n", stderr=""
        )

    monkeypatch.setattr(mutmut_gate, "resolve_repo_root", lambda: repo)
    monkeypatch.setattr(mutmut_gate, "_default_run_cmd", fake_run)
    rc = main(["--batch", str(manifest), "--story-id", "orc-03"])
    out = capsys.readouterr().out

    assert rc == 0
    assert any("--max-children" in cmd and "2" in cmd for cmd in executed_cmds)
    assert "## Mutmut Batch Summary (`orc-03`)" in out
    assert "| apps/api | src/orcia_api/mod_a.py | 1 | 1 | 0 | 0 | 0 | 50.00% | PASS |" in out
    assert (
        "| packages/orcia-core | src/orcia_core/core_a.py | 3 | 0 | 0 | 0 | 0 | 100.00% | PASS |"
        in out
    )

    out_file = repo / ".agent_check" / "tmp" / "mutmut-results-orc-03.json"
    assert out_file.is_file()
    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert payload["story_id"] == "orc-03"
    ts = payload["generated_at_utc"]
    assert isinstance(ts, str) and ts.endswith("Z")
    assert payload["passed"] is True
    assert payload["totals"] == {
        "targets": 2,
        "passed": 2,
        "failed": 0,
        "killed": 4,
        "survived": 1,
        "suspicious": 0,
        "score_percent": 80.0,
    }
    assert len(payload["results"]) == 2
    assert payload["results"][0] == {
        "package": "apps/api",
        "only_mutate": ["src/orcia_api/mod_a.py"],
        "test_selection": ["tests/unit/test_a.py"],
        "baseline_path": ".agent_check/tmp/api_base.json",
        "killed": 1,
        "survived": 1,
        "suspicious": 0,
        "timeout": 0,
        "no_tests": 0,
        "score_percent": 50.0,
        "new_survivors": [],
        "passed": True,
        "exit_code": 0,
        "reasons": [],
    }


def test_batch_partial_failure_continues_all_targets_and_returns_1(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = _init_repo(tmp_path)
    manifest = _write_json(
        repo / "manifest.json",
        {
            "targets": [
                {
                    "package": "apps/api",
                    "only_mutate": ["src/orcia_api/mod_a.py"],
                    "test_selection": ["tests/unit/test_a.py"],
                    "min_score": 80.0,
                },
                {
                    "package": "apps/worker",
                    "only_mutate": ["src/orcia_worker/w.py"],
                    "test_selection": ["tests/unit/test_b.py"],
                },
            ]
        },
    )
    calls: list[int] = []

    def fake_run(cmd: list[str], _cwd: Path) -> subprocess.CompletedProcess[str]:
        if cmd[1] == "run":
            calls.append(1)
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        if len(calls) == 1:
            return subprocess.CompletedProcess(
                cmd, 0, stdout="m1: killed\nm2: survived\n", stderr=""
            )
        return subprocess.CompletedProcess(cmd, 0, stdout="w1: killed\nw2: killed\n", stderr="")

    custom_out = repo / "custom" / "results.json"
    rc = run_mutmut_batch(repo, batch_path=manifest, results_out=custom_out, run_cmd_fn=fake_run)
    out = capsys.readouterr().out

    assert rc == 1
    assert len(calls) == 2
    assert "## Mutmut Batch Summary (`batch`)" in out
    assert "| apps/api | src/orcia_api/mod_a.py | 1 | 1 | 0 | 0 | 0 | 50.00% | FAIL |" in out
    assert "| apps/worker | src/orcia_worker/w.py | 2 | 0 | 0 | 0 | 0 | 100.00% | PASS |" in out

    payload = json.loads(custom_out.read_text(encoding="utf-8"))
    assert payload["story_id"] == "batch"
    assert payload["passed"] is False
    assert payload["totals"] == {
        "targets": 2,
        "passed": 1,
        "failed": 1,
        "killed": 3,
        "survived": 1,
        "suspicious": 0,
        "score_percent": 75.0,
    }
    assert payload["results"][0]["passed"] is False
    assert payload["results"][0]["exit_code"] == 1
    assert any("50.0% < required 80.0%" in r for r in payload["results"][0]["reasons"])
    assert payload["results"][1]["passed"] is True
    assert payload["results"][1]["exit_code"] == 0


def test_cli_exit_2_on_empty_only_mutate_and_test_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = _init_repo(tmp_path)
    monkeypatch.setattr(mutmut_gate, "resolve_repo_root", lambda: repo)
    monkeypatch.setattr(mutmut_gate, "_default_run_cmd", _never_run)

    for argv in (
        ["--package", "apps/api", "--only-mutate", "", "--test-path", "tests/unit/test_a.py"],
        ["--package", "apps/api", "--only-mutate", "   ", "--test-path", "tests/unit/test_a.py"],
        ["--package", "apps/api", "--only-mutate", "src/orcia_api/a.py", "--test-path", ""],
        ["--package", "apps/api", "--only-mutate", "src/orcia_api/a.py"],
        ["--package", "apps/api", "--test-path", "tests/unit/test_a.py"],
    ):
        assert main(argv) == 2

    assert (
        run_mutmut_gate(
            repo,
            package_dir="apps/api",
            only_mutate=[],
            test_paths=[],
            run_cmd_fn=_never_run,
        )
        == 2
    )
    with pytest.raises(SystemExit) as exc_info:
        main(["--package", "apps/api", "--batch", "manifest.json"])
    assert exc_info.value.code == 2


def test_batch_exit_2_validation_guards_never_execute_mutmut(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)

    def _tgt(om: list[str], ts: list[str]) -> dict[str, object]:
        return {"targets": [{"package": "apps/api", "only_mutate": om, "test_selection": ts}]}

    bad_manifests: list[dict[str, object]] = [
        {"targets": []},
        _tgt([], ["tests/unit/test_a.py"]),
        _tgt(["  "], ["tests/unit/test_a.py"]),
        _tgt(["src/orcia_api/a.py"], []),
        _tgt(["src/orcia_api/a.py"], ["tests/unit/missing.py"]),
    ]
    for idx, data in enumerate(bad_manifests):
        mpath = _write_json(repo / f"bad_{idx}.json", data)
        assert run_mutmut_batch(repo, batch_path=mpath, run_cmd_fn=_never_run) == 2


def test_baseline_missing_or_mismatched_metadata_exits_2_cli_and_batch(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path)
    bad_baselines = [
        {"only_mutate": ["src/orcia_api/mod_a.py"], "survivors": []},
        {"package": "apps/api", "survivors": []},
        {"package": "apps/worker", "only_mutate": ["src/orcia_api/mod_a.py"], "survivors": []},
        {"package": "apps/api", "only_mutate": ["src/orcia_api/other.py"], "survivors": []},
    ]
    for idx, base_data in enumerate(bad_baselines):
        bpath = _write_json(repo / f"base_{idx}.json", base_data)
        rc_cli = run_mutmut_gate(
            repo,
            package_dir="apps/api",
            only_mutate=["src/orcia_api/mod_a.py"],
            test_paths=["tests/unit/test_a.py"],
            baseline_survivors=bpath,
            run_cmd_fn=_never_run,
        )
        assert rc_cli == 2
        manifest = _write_json(
            repo / f"batch_bad_base_{idx}.json",
            {
                "targets": [
                    {
                        "package": "packages/orcia-core",
                        "only_mutate": ["src/orcia_core/ok.py"],
                        "test_selection": ["tests/unit/test_b.py"],
                    },
                    {
                        "package": "apps/api",
                        "only_mutate": ["src/orcia_api/mod_a.py"],
                        "test_selection": ["tests/unit/test_a.py"],
                        "baseline_path": str(bpath),
                    },
                ]
            },
        )
        assert run_mutmut_batch(repo, batch_path=manifest, run_cmd_fn=_never_run) == 2
