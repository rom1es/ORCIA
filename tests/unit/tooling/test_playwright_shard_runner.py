"""Unit tests for the fail-closed Playwright shard runner."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from scripts.agent_check import main as cli_main
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.playwright_shards import (
    discover_playwright_specs,
    extract_executed_specs_from_report,
    partition_specs_deterministically,
    run_playwright_shards,
)
from scripts.agent_check_lib.runner_exec import CommandResult


def _make_e2e_repo(tmp_path: Path, spec_names: tuple[str, ...]) -> tuple[Path, ToolchainEnv]:
    repo = tmp_path / "repo"
    e2e_dir = repo / "apps" / "web" / "e2e"
    e2e_dir.mkdir(parents=True)
    for rel in spec_names:
        target = e2e_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("// playwright spec\n", encoding="utf-8")
    (repo / ".venv" / "bin").mkdir(parents=True)
    env = ToolchainEnv(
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
    return repo, env


def _pw_report(specs: list[tuple[str, str, bool]]) -> dict[str, Any]:
    suite_specs = []
    for file_path, status, has_res in specs:
        ok = status == "passed"
        suite_specs.append(
            {
                "title": f"spec-{file_path}",
                "ok": ok,
                "file": file_path,
                "tests": [
                    {
                        "status": "expected" if ok else "unexpected",
                        "results": [{"status": status}] if has_res else [],
                    }
                ],
            }
        )
    return {"suites": [{"title": "root", "suites": [{"title": "s", "specs": suite_specs}]}]}


def test_discover_playwright_specs_supports_dir_glob_explicit_and_fails_closed(
    tmp_path: Path,
) -> None:
    repo, _ = _make_e2e_repo(
        tmp_path, ("02-assistant.spec.ts", "00-smoke.spec.ts", "nested/03-nested.spec.ts")
    )
    assert discover_playwright_specs(repo) == [
        "apps/web/e2e/00-smoke.spec.ts",
        "apps/web/e2e/02-assistant.spec.ts",
        "apps/web/e2e/nested/03-nested.spec.ts",
    ]
    assert discover_playwright_specs(repo, ["apps/web/e2e/0*.spec.ts"]) == [
        "apps/web/e2e/00-smoke.spec.ts",
        "apps/web/e2e/02-assistant.spec.ts",
    ]
    assert discover_playwright_specs(repo, ["apps/web/e2e/nested/03-nested.spec.ts"]) == [
        "apps/web/e2e/nested/03-nested.spec.ts",
    ]
    with pytest.raises((FileNotFoundError, ValueError)):
        discover_playwright_specs(repo, ["apps/web/e2e/does-not-exist.spec.ts"])
    empty_repo, _ = _make_e2e_repo(tmp_path / "empty", ())
    with pytest.raises(ValueError):
        discover_playwright_specs(empty_repo)


def test_partition_specs_deterministically_balances_and_validates() -> None:
    specs = ["s0", "s1", "s2", "s3", "s4"]
    shards = partition_specs_deterministically(specs, 3)
    assert shards == [["s0", "s3"], ["s1", "s4"], ["s2"]]
    flat = [s for bucket in shards for s in bucket]
    assert sorted(flat) == sorted(specs) and len(flat) == len(specs)
    assert partition_specs_deterministically(["s0", "s1"], 5) == [["s0"], ["s1"]]
    with pytest.raises(ValueError):
        partition_specs_deterministically(specs, 0)
    with pytest.raises(ValueError):
        partition_specs_deterministically(specs, -2)


def test_extract_executed_specs_normalizes_and_requires_non_empty_results() -> None:
    passed = [{"status": "passed"}]
    nested_suite = {
        "title": "sub",
        "specs": [
            {
                "title": "full",
                "file": "apps/web/e2e/02-chat.spec.ts",
                "ok": True,
                "tests": [{"results": passed}],
            },
            {
                "title": "skip",
                "file": "03-never-ran.spec.ts",
                "ok": True,
                "tests": [{"results": []}],
            },
        ],
    }
    report = {
        "suites": [
            {
                "title": "top",
                "file": "01-day0.spec.ts",
                "specs": [{"title": "r", "ok": True, "tests": [{"results": passed}]}],
                "suites": [nested_suite],
            }
        ]
    }
    assert extract_executed_specs_from_report(report) == {
        "apps/web/e2e/01-day0.spec.ts",
        "apps/web/e2e/02-chat.spec.ts",
    }


def test_run_playwright_shards_isolates_env_and_passes_on_full_coverage(tmp_path: Path) -> None:
    spec_names = ("00-a.spec.ts", "01-b.spec.ts", "02-c.spec.ts", "03-d.spec.ts")
    repo, env_info = _make_e2e_repo(tmp_path, spec_names)
    verdict_path = tmp_path / "verdict.json"
    seen_envs: list[dict[str, str]] = []

    def fake_runner(
        cmd: list[str], _cwd: Path, env: dict[str, str], _timeout_s: int
    ) -> CommandResult:
        seen_envs.append(dict(env))
        out_name = env["PLAYWRIGHT_JSON_OUTPUT_NAME"]
        idx = int(out_name.removeprefix("playwright-results-shard-").removesuffix(".json"))
        assigned = [arg for arg in cmd if arg.endswith(".spec.ts")]
        report = _pw_report([(spec, "passed", True) for spec in assigned])
        (repo / "apps" / "web" / out_name).write_text(json.dumps(report), encoding="utf-8")
        assert env["ORCIA_E2E_WEB_PORT"] == str(3101 + idx)
        assert env["ORCIA_E2E_API_PORT"] == str(8100 + idx)
        assert env["ORCIA_E2E_STATE_FILE"] == f".orcia-run/e2e-stack-state-shard-{idx}.json"
        return CommandResult(returncode=0, stdout="ok", stderr="")

    verdict = run_playwright_shards(
        env_info, shard_count=2, concurrency=2, verdict_path=verdict_path, runner=fake_runner
    )
    assert verdict.passed is True and verdict.missing_specs == []
    assert verdict.expected_specs == [f"apps/web/e2e/{name}" for name in spec_names]
    assert verdict.executed_specs == verdict.expected_specs
    for key in ("ORCIA_E2E_WEB_PORT", "ORCIA_E2E_API_PORT", "ORCIA_E2E_STATE_FILE"):
        assert len({e[key] for e in seen_envs}) == 2
    persisted = json.loads(verdict_path.read_text(encoding="utf-8"))
    assert persisted["schema_version"] == 1 and persisted["passed"] is True
    assert persisted["shard_count"] == 2 and persisted["concurrency"] == 2
    assert persisted["missing_specs"] == [] and len(persisted["shards"]) == 2


def test_run_playwright_shards_anti_degradation_fails_when_specs_dropped(tmp_path: Path) -> None:
    repo, env_info = _make_e2e_repo(tmp_path, ("00-a.spec.ts", "01-b.spec.ts"))

    def fake_runner(
        _cmd: list[str], _cwd: Path, env: dict[str, str], _timeout_s: int
    ) -> CommandResult:
        out_name = env["PLAYWRIGHT_JSON_OUTPUT_NAME"]
        items = [("00-a.spec.ts", "passed", True)] if out_name.endswith("-0.json") else []
        (repo / "apps" / "web" / out_name).write_text(
            json.dumps(_pw_report(items)), encoding="utf-8"
        )
        return CommandResult(returncode=0, stdout="ok", stderr="")

    verdict = run_playwright_shards(
        env_info, shard_count=2, verdict_path=tmp_path / "degraded.json", runner=fake_runner
    )
    assert verdict.passed is False
    assert verdict.missing_specs == ["apps/web/e2e/01-b.spec.ts"]


def test_run_playwright_shards_fails_on_timeout_malformed_json_and_failed_test(
    tmp_path: Path,
) -> None:
    repo, env_info = _make_e2e_repo(tmp_path, ("00-a.spec.ts", "01-b.spec.ts"))

    def timeout_runner(cmd: list[str], _c: Path, _e: dict[str, str], to: int) -> CommandResult:
        raise subprocess.TimeoutExpired(cmd, to, output="", stderr="shard timed out")

    v_timeout = run_playwright_shards(
        env_info, shard_count=2, verdict_path=tmp_path / "to.json", runner=timeout_runner
    )
    assert v_timeout.passed is False and all(s.timed_out is True for s in v_timeout.shards)

    v_missing = run_playwright_shards(
        env_info,
        shard_count=1,
        verdict_path=tmp_path / "missing.json",
        runner=lambda *_a: CommandResult(returncode=0, stdout="", stderr=""),
    )
    assert v_missing.passed is False

    def malformed_runner(
        _cmd: list[str], _cwd: Path, env: dict[str, str], _timeout_s: int
    ) -> CommandResult:
        (repo / "apps" / "web" / env["PLAYWRIGHT_JSON_OUTPUT_NAME"]).write_text(
            "{bad-json", encoding="utf-8"
        )
        return CommandResult(returncode=0, stdout="", stderr="")

    assert (
        run_playwright_shards(
            env_info, shard_count=1, verdict_path=tmp_path / "bad.json", runner=malformed_runner
        ).passed
        is False
    )

    def failed_test_runner(
        _cmd: list[str], _cwd: Path, env: dict[str, str], _timeout_s: int
    ) -> CommandResult:
        report = _pw_report([("00-a.spec.ts", "timedOut", True), ("01-b.spec.ts", "passed", True)])
        (repo / "apps" / "web" / env["PLAYWRIGHT_JSON_OUTPUT_NAME"]).write_text(
            json.dumps(report), encoding="utf-8"
        )
        return CommandResult(returncode=0, stdout="", stderr="")

    assert (
        run_playwright_shards(
            env_info, shard_count=1, verdict_path=tmp_path / "fail.json", runner=failed_test_runner
        ).passed
        is False
    )


def test_cli_e2e_shards_entrypoint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, env_info = _make_e2e_repo(tmp_path, ("00-a.spec.ts", "01-b.spec.ts"))
    verdict_out = tmp_path / "cli_shards_verdict.json"

    def fake_exec(cmd: list[str], _c: Path, env: dict[str, str], _t: int) -> CommandResult:
        assigned = [arg for arg in cmd if arg.endswith(".spec.ts")]
        (repo / "apps" / "web" / env["PLAYWRIGHT_JSON_OUTPUT_NAME"]).write_text(
            json.dumps(_pw_report([(s, "passed", True) for s in assigned])), encoding="utf-8"
        )
        return CommandResult(returncode=0, stdout="ok", stderr="")

    monkeypatch.setattr("scripts.agent_check.resolve_toolchain_env", lambda _r: env_info)
    monkeypatch.setattr(
        "scripts.agent_check_lib.playwright_shards._run_subprocess_with_timeout", fake_exec
    )
    argv = [
        "e2e-shards",
        "--spec-scope",
        "apps/web/e2e/00-a.spec.ts",
        "apps/web/e2e/01-b.spec.ts",
        "--shards",
        "2",
        "--concurrency",
        "2",
        "--shard-timeout-s",
        "45",
        "--verdict-out",
        str(verdict_out),
    ]
    assert cli_main(argv) == 0
    payload = json.loads(verdict_out.read_text(encoding="utf-8"))
    assert payload["passed"] is True and payload["shard_count"] == 2
    assert payload["concurrency"] == 2 and payload["missing_specs"] == []
