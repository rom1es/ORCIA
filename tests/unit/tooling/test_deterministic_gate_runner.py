"""Unit tests for the independent zero-trust deterministic gate runner."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from scripts.agent_check import main as cli_main
from scripts.agent_check_lib.coverage_gate import evaluate_tier1_coverage_xml
from scripts.agent_check_lib.coverage_gate import main as coverage_gate_main
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.gate_runner import (
    build_gate_plan,
    extract_worker_claim_passed,
    run_deterministic_gates,
    should_trigger_site_check,
)
from scripts.agent_check_lib.impact import DEFAULT_ALWAYS_RUN_AUDITS
from scripts.agent_check_lib.runner_exec import CommandResult


def _make_gate_repo(tmp_path: Path, *, create_binaries: bool = True) -> tuple[Path, ToolchainEnv]:
    repo = tmp_path / "repo"
    (repo / ".venv" / "bin").mkdir(parents=True)
    for name in ("ruff", "mypy", "lint-imports"):
        if create_binaries:
            (repo / ".venv" / "bin" / name).write_text("#!/bin/sh\n", encoding="utf-8")
    for rel in (
        "scripts/lint_tests.py",
        "scripts/agent_check_lib/coverage_gate.py",
        "tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py",
        "tests/unit/test_integration_no_manual_app_state_audit.py",
        "packages/orcia-core/src/mod.py",
        "apps/api/src/orcia_api/routers/items.py",
    ):
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# placeholder\n", encoding="utf-8")

    env_info = ToolchainEnv(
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
    return repo, env_info


def test_english_dev_audit_is_in_always_run_audits() -> None:
    assert "tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py" in (
        DEFAULT_ALWAYS_RUN_AUDITS
    )


@pytest.mark.parametrize(
    ("touched", "expected"),
    [
        (["docs/product/capabilities.yaml"], True),
        (["docs/product/capabilities-index.md"], True),
        (
            [
                "docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md"
            ],
            True,
        ),
        (["apps/web/src/routes/dashboard.tsx"], True),
        (["apps/web/src/router.tsx"], True),
        (["apps/api/src/orcia_api/routers/auth.py"], True),
        (["packages/orcia-core/src/mod.py", "apps/web/src/App.tsx", "README.md"], False),
    ],
)
def test_should_trigger_site_check_paths(touched: list[str], expected: bool) -> None:
    assert should_trigger_site_check(touched) is expected


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (None, None),
        ({}, None),
        ({"passed": True}, True),
        ({"passed": False}, False),
        ({"status": "passed"}, True),
        ({"status": "failed"}, False),
    ],
)
def test_extract_worker_claim_passed(
    payload: dict[str, object] | None, expected: bool | None
) -> None:
    assert extract_worker_claim_passed(payload) is expected


@pytest.mark.parametrize(
    ("failing_gate", "timeout_mode"),
    [
        ("mypy", False),
        ("english-dev-audit", False),
        ("no-manual-app-state-audit", False),
        ("coverage-gate", False),
        ("site-check", False),
        ("mypy", True),
        ("site-check", True),
    ],
)
def test_zero_trust_rejects_worker_passed_claim_on_gate_failure_or_timeout(
    tmp_path: Path, failing_gate: str, timeout_mode: bool
) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    cov_xml = tmp_path / "coverage.xml"
    cov_xml.write_text("<coverage/>", encoding="utf-8")
    verdict_path = tmp_path / "out" / "verdict.json"
    touched = ["apps/api/src/orcia_api/routers/items.py"]

    def fake_runner(
        cmd: list[str], _cwd: Path, _env: dict[str, str], timeout_s: int
    ) -> CommandResult:
        cmd_str = " ".join(cmd)
        matched = (
            (failing_gate == "mypy" and "mypy" in cmd[0])
            or (failing_gate == "english-dev-audit" and "english_dev_audit" in cmd_str)
            or (failing_gate == "no-manual-app-state-audit" and "no_manual_app_state" in cmd_str)
            or (failing_gate == "coverage-gate" and "coverage_gate.py" in cmd_str)
            or (failing_gate == "site-check" and "site:check" in cmd_str)
        )
        if matched:
            if timeout_mode:
                raise subprocess.TimeoutExpired(cmd, timeout_s, output="partial out", stderr="late")
            return CommandResult(returncode=1, stdout="gate failed", stderr="err detail")
        return CommandResult(returncode=0, stdout="ok", stderr="")

    profile = "pre-merge" if failing_gate == "coverage-gate" else "post-worker"
    verdict = run_deterministic_gates(
        env_info,
        profile=profile,
        touched_files=touched,
        worker_finish={"passed": True},
        verdict_path=verdict_path,
        coverage_xml_path=cov_xml,
        timeout_s=15,
        runner=fake_runner,
    )

    assert verdict.passed is False
    assert verdict.worker_claim_passed is True
    assert verdict.worker_claim_contradicted is True
    assert verdict_path.is_file()
    persisted = json.loads(verdict_path.read_text(encoding="utf-8"))
    assert persisted["passed"] is False
    assert persisted["worker_claim_contradicted"] is True
    failed_checks = [c for c in persisted["checks"] if c["name"] == failing_gate]
    assert len(failed_checks) == 1
    assert failed_checks[0]["passed"] is False
    assert failed_checks[0]["timed_out"] is timeout_mode


def test_fails_closed_when_required_binary_or_script_is_missing(tmp_path: Path) -> None:
    repo, env_info = _make_gate_repo(tmp_path, create_binaries=False)
    verdict_path = tmp_path / "verdict_missing.json"

    verdict = run_deterministic_gates(
        env_info,
        profile="post-worker",
        touched_files=["packages/orcia-core/src/mod.py"],
        worker_finish={"passed": True},
        verdict_path=verdict_path,
        runner=lambda *_a: CommandResult(returncode=0, stdout="", stderr=""),
    )

    assert verdict.passed is False
    assert verdict.worker_claim_contradicted is True
    assert any(c.missing for c in verdict.checks)


def test_pre_merge_fails_closed_when_coverage_xml_absent_and_py_changed(tmp_path: Path) -> None:
    _repo, env_info = _make_gate_repo(tmp_path)
    verdict_path = tmp_path / "pre_merge_missing_xml.json"

    verdict = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        touched_files=["packages/orcia-core/src/mod.py"],
        worker_finish={"passed": True},
        verdict_path=verdict_path,
        coverage_xml_path=None,
        runner=lambda *_a: CommandResult(returncode=0, stdout="ok", stderr=""),
    )
    assert verdict.passed is False
    assert verdict.worker_claim_contradicted is True

    absent_xml = tmp_path / "does_not_exist.xml"
    rc_default, msg_default = evaluate_tier1_coverage_xml(absent_xml)
    assert rc_default == 0
    assert "skipped" in msg_default

    rc_strict, msg_strict = evaluate_tier1_coverage_xml(absent_xml, fail_on_missing=True)
    assert rc_strict == 1
    assert "missing" in msg_strict

    cli_rc = coverage_gate_main(
        ["--xml", str(absent_xml), "--mode", "enforce", "--fail-on-missing"]
    )
    assert cli_rc == 1


def test_passing_run_and_cli_gate_entrypoint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    cov_xml = tmp_path / "coverage.xml"
    cov_xml.write_text("<coverage/>", encoding="utf-8")
    finish_json = tmp_path / "finish.json"
    finish_json.write_text(json.dumps({"passed": True}), encoding="utf-8")
    verdict_out = tmp_path / "cli_verdict.json"

    plan = build_gate_plan(
        env_info,
        profile="post-fixer",
        touched_files=["packages/orcia-core/src/mod.py"],
        extra_mypy_targets=["scripts/lint_tests.py"],
    )
    assert any(spec.name == "mypy" and "scripts/lint_tests.py" in spec.command for spec in plan)

    verdict = run_deterministic_gates(
        env_info,
        profile="post-worker",
        touched_files=["packages/orcia-core/src/mod.py"],
        worker_finish={"passed": True},
        verdict_path=verdict_out,
        runner=lambda *_a: CommandResult(returncode=0, stdout="ok", stderr=""),
    )
    assert verdict.passed is True
    assert verdict.worker_claim_contradicted is False
    assert json.loads(verdict_out.read_text(encoding="utf-8"))["passed"] is True

    monkeypatch.setattr("scripts.agent_check.resolve_toolchain_env", lambda _r: env_info)
    monkeypatch.setattr(
        "scripts.agent_check.normalize_file_args",
        lambda _r, _f: ["packages/orcia-core/src/mod.py"],
    )
    monkeypatch.setattr(
        "scripts.agent_check_lib.gate_runner._run_subprocess_with_timeout",
        lambda *_a: CommandResult(returncode=0, stdout="ok", stderr=""),
    )
    cli_rc = cli_main(
        [
            "gate",
            "--profile",
            "pre-merge",
            "--worker-finish",
            str(finish_json),
            "--verdict-out",
            str(verdict_out),
            "--coverage-xml",
            str(cov_xml),
            "--timeout-s",
            "45",
        ]
    )
    assert cli_rc == 0
    cli_data = json.loads(verdict_out.read_text(encoding="utf-8"))
    assert cli_data["profile"] == "pre-merge"
    assert cli_data["passed"] is True
    assert cli_data["worker_claim_contradicted"] is False
