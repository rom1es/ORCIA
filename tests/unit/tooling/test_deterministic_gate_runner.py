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
    SPINE_SCRIPT_REL,
    SPINE_WORKSPACE_REL,
    build_gate_plan,
    extract_worker_claim_passed,
    run_deterministic_gates,
    should_trigger_site_check,
)
from scripts.agent_check_lib.impact import DEFAULT_ALWAYS_RUN_AUDITS
from scripts.agent_check_lib.runner_exec import CommandResult


def _ok_gate_result(cmd: list[str]) -> CommandResult:
    if "lint_spine.py" in " ".join(cmd):
        out = json.dumps({"ok": True, "total_findings": 0})
        return CommandResult(returncode=0, stdout=out, stderr="")
    return CommandResult(returncode=0, stdout="ok", stderr="")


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


def test_english_dev_audit_excluded_from_impact_but_enforced_in_gate_runner(
    tmp_path: Path,
) -> None:
    assert "tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py" not in (
        DEFAULT_ALWAYS_RUN_AUDITS
    )
    _repo, env_info = _make_gate_repo(tmp_path)
    for profile in ("post-worker", "post-fixer", "pre-merge"):
        check_names = [
            spec.name for spec in build_gate_plan(env_info, profile=profile, touched_files=[])
        ]
        assert "english-dev-audit" in check_names


@pytest.mark.parametrize(
    ("touched", "expected"),
    [
        (["docs/product/capabilities.yaml"], True),
        (["docs/product/capabilities-index.md"], True),
        (["docs/architecture/ARCHITECTURE-SPINE.md"], True),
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
        return _ok_gate_result(cmd)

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
        runner=lambda cmd, *_a: _ok_gate_result(cmd),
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
        runner=lambda cmd, *_a: _ok_gate_result(cmd),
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
        lambda cmd, *_a: _ok_gate_result(cmd),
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


def test_pre_merge_closure_gates_and_lint_spine_fail_closed(tmp_path: Path) -> None:
    assert SPINE_WORKSPACE_REL == "docs/architecture"
    assert (
        Path(__file__).resolve().parents[3] / SPINE_WORKSPACE_REL / "ARCHITECTURE-SPINE.md"
    ).is_file()
    repo, env_info = _make_gate_repo(tmp_path)
    for rel in (
        SPINE_SCRIPT_REL,
        "scripts/check_agent_rules.py",
        "scripts/lint_agent_governance.py",
        "scripts/generate_test_fixture_index.py",
        "scripts/check_implementation_docs.py",
        "scripts/export_openapi.py",
        "scripts/generate_vitest_openapi_mocks.py",
    ):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text("# stub\n", encoding="utf-8")
    (repo / SPINE_WORKSPACE_REL).mkdir(parents=True, exist_ok=True)
    cov_xml = tmp_path / "cov.xml"
    cov_xml.write_text("<coverage/>", encoding="utf-8")

    post_names = {
        s.name for s in build_gate_plan(env_info, profile="post-worker", touched_files=[])
    }
    pre_specs = build_gate_plan(
        env_info, profile="pre-merge", touched_files=[], coverage_xml_path=cov_xml
    )
    pre_names = {s.name for s in pre_specs}
    expected_closure = {
        "lint-imports",
        "lint-spine",
        "rules-lint",
        "governance-lint",
        "fixture-index",
        "implementation-docs",
        "openapi-check",
        "vitest-openapi-mocks",
    }
    assert expected_closure.issubset(pre_names)
    assert not (expected_closure & post_names)
    assert "coverage-gate" not in pre_names  # non-git fallback with touched_files=[]

    for bad_stdout in (json.dumps({"ok": False, "total_findings": 1}), "{bad-json"):
        verdict = run_deterministic_gates(
            env_info,
            profile="pre-merge",
            touched_files=[],
            coverage_xml_path=cov_xml,
            verdict_path=tmp_path / "v_spine.json",
            runner=lambda cmd, *_a, out=bad_stdout: (
                CommandResult(0, out, "")
                if "lint_spine.py" in " ".join(cmd)
                else _ok_gate_result(cmd)
            ),
        )
        assert verdict.passed is False
        spine_chk = next(c for c in verdict.checks if c.name == "lint-spine")
        assert spine_chk.passed is False and spine_chk.exit_code == 1


def test_pre_merge_git_branch_diff_file_and_coverage_xml_resolution(tmp_path: Path) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    for cmd_str in (
        "init -b main",
        "config user.email ci@orcia.local",
        "config user.name CI",
        "add .",
        "commit -m init",
        "checkout -b feat/x",
    ):
        subprocess.run(["git", *cmd_str.split()], cwd=repo, check=True, capture_output=True)
    (repo / "packages" / "orcia-core" / "src" / "mod.py").write_text("X = 2\n", encoding="utf-8")
    for cmd_str in ("add .", "commit -m py"):
        subprocess.run(["git", *cmd_str.split()], cwd=repo, check=True, capture_output=True)

    default_xml = repo / ".agent_check" / "coverage.xml"
    default_xml.parent.mkdir(parents=True, exist_ok=True)
    default_xml.write_text("<coverage/>", encoding="utf-8")

    seen_cmds: list[list[str]] = []

    def _rec_runner(cmd: list[str], *_a: object) -> CommandResult:
        seen_cmds.append(cmd)
        return _ok_gate_result(cmd)

    verdict = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        touched_files=[],
        coverage_xml_path=None,
        verdict_path=tmp_path / "v_ok.json",
        runner=_rec_runner,
    )
    assert verdict.passed is True
    dc_cmd = next(c for c in seen_cmds if "diff_cover.diff_cover_tool" in c)
    assert "--diff-file" in dc_cmd and "--compare-branch=main" not in dc_cmd
    assert str(default_xml) in dc_cmd

    verdict_explicit_missing = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        touched_files=[],
        coverage_xml_path=tmp_path / "explicit_missing.xml",
        verdict_path=tmp_path / "v_missing.json",
        runner=_rec_runner,
    )
    assert verdict_explicit_missing.passed is False
    assert "explicit_missing.xml" in (verdict_explicit_missing.failure_reason or "")


def test_gate_auto_format_and_skip_coverage_flags(tmp_path: Path) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    seen_cmds: list[list[str]] = []

    def _rec(cmd: list[str], *_a: object) -> CommandResult:
        seen_cmds.append(cmd)
        return _ok_gate_result(cmd)

    verdict = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        touched_files=["packages/orcia-core/src/mod.py"],
        coverage_xml_path=None,
        verdict_path=tmp_path / "v_skip_cov.json",
        skip_coverage=True,
        auto_format=True,
        runner=_rec,
    )
    assert verdict.passed is True
    assert seen_cmds[0] == [
        str(env_info.ruff_bin),
        "check",
        "--fix",
        "packages/orcia-core/src/mod.py",
    ]
    assert seen_cmds[1] == [str(env_info.ruff_bin), "format", "packages/orcia-core/src/mod.py"]
    assert seen_cmds[2] == [str(env_info.ruff_bin), "check", "."]
    assert not any(c.name in {"coverage-gate", "diff-cover"} for c in verdict.checks)


def _add_ts_workspace(
    repo: Path, *, with_web: bool = True, audit_files: tuple[str, ...] = ()
) -> None:
    pkgs = ["packages/api-client", "packages/ui"]
    if with_web:
        pkgs.append("apps/web")
    for pkg_dir in pkgs:
        manifest = repo / pkg_dir / "package.json"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text("{}", encoding="utf-8")
    for rel in audit_files:
        target = repo / "apps" / "web" / "src" / "__tests__" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("// audit\n", encoding="utf-8")


@pytest.mark.parametrize("profile", ["post-worker", "post-fixer"])
@pytest.mark.parametrize(
    "touched",
    [
        ["apps/web/src/App.tsx"],
        ["./apps/web/src/App.tsx"],
        [r"apps\web\src\App.tsx"],
    ],
)
def test_post_worker_and_fixer_schedule_web_typecheck_with_normalized_paths(
    tmp_path: Path, profile: str, touched: list[str]
) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    _add_ts_workspace(repo, with_web=True, audit_files=())
    specs = {
        s.name: s.command for s in build_gate_plan(env_info, profile=profile, touched_files=touched)
    }
    assert specs["ts-typecheck:@orcia/web"] == ["pnpm", "--filter", "@orcia/web", "typecheck"]
    assert "ui-vitest-audits" not in specs


@pytest.mark.parametrize(
    ("touched", "with_web", "expected_pkgs", "expect_audits"),
    [
        (["packages/ui/src/Button.tsx"], True, ["@orcia/ui", "@orcia/web"], True),
        (["packages/api-client/src/client.ts"], True, ["@orcia/api-client", "@orcia/web"], False),
        (
            ["packages/ui/src/Button.tsx", "apps/web/src/App.tsx"],
            True,
            ["@orcia/ui", "@orcia/web"],
            True,
        ),
        (["packages/ui/src/Button.tsx"], False, ["@orcia/ui"], False),
        (["packages/api-client/src/client.ts"], False, ["@orcia/api-client"], False),
        (["package.json"], True, ["@orcia/api-client", "@orcia/ui", "@orcia/web"], False),
        (["pnpm-lock.yaml"], True, ["@orcia/api-client", "@orcia/ui", "@orcia/web"], False),
        (["turbo.json"], True, ["@orcia/api-client", "@orcia/ui", "@orcia/web"], False),
        (["apps/web/README.md"], True, [], False),
        (["packages/ui/README.md"], True, [], False),
    ],
)
def test_ts_consumer_expansion_and_audit_trigger_matrix(
    tmp_path: Path,
    touched: list[str],
    with_web: bool,
    expected_pkgs: list[str],
    expect_audits: bool,
) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    audits = (
        "b-audit.test.tsx",
        "a-audit.test.ts",
        "nested/c-audit.test.ts",
        "ignore.test.tsx",
    )
    _add_ts_workspace(repo, with_web=with_web, audit_files=audits if with_web else ())
    specs = build_gate_plan(env_info, profile="post-worker", touched_files=touched)
    ts_names = [s.name for s in specs if s.name.startswith("ts-typecheck:")]
    assert ts_names == [f"ts-typecheck:{pkg}" for pkg in expected_pkgs]
    by_name = {s.name: s.command for s in specs}
    if expect_audits:
        assert by_name["ui-vitest-audits"] == [
            "pnpm",
            "--filter",
            "@orcia/web",
            "exec",
            "vitest",
            "run",
            "src/__tests__/a-audit.test.ts",
            "src/__tests__/b-audit.test.tsx",
            "src/__tests__/nested/c-audit.test.ts",
        ]
        assert not any("*" in arg for arg in by_name["ui-vitest-audits"])
    else:
        assert "ui-vitest-audits" not in by_name


@pytest.mark.parametrize("ext", [".ts", ".tsx", ".js", ".mjs", ".json", ".css"])
@pytest.mark.parametrize("pkg_prefix", ["packages/ui", "apps/web"])
def test_ui_vitest_audits_triggers_on_all_ts_code_exts(
    tmp_path: Path, ext: str, pkg_prefix: str
) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    _add_ts_workspace(repo, with_web=True, audit_files=("smoke-audit.test.ts",))
    specs = build_gate_plan(
        env_info, profile="post-fixer", touched_files=[f"{pkg_prefix}/src/file{ext}"]
    )
    by_name = {s.name: s.command for s in specs}
    assert by_name["ui-vitest-audits"] == [
        "pnpm",
        "--filter",
        "@orcia/web",
        "exec",
        "vitest",
        "run",
        "src/__tests__/smoke-audit.test.ts",
    ]


def test_ui_vitest_audits_skips_when_tests_dir_missing(tmp_path: Path) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    _add_ts_workspace(repo, with_web=True, audit_files=())
    specs = build_gate_plan(env_info, profile="post-worker", touched_files=["apps/web/src/App.tsx"])
    assert "ui-vitest-audits" not in {s.name for s in specs}


def test_pre_merge_excludes_ts_typecheck_and_ui_vitest_audits(tmp_path: Path) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    _add_ts_workspace(repo, with_web=True, audit_files=("a-audit.test.ts",))
    specs = build_gate_plan(
        env_info,
        profile="pre-merge",
        touched_files=["packages/ui/src/Button.tsx", "apps/web/src/App.tsx"],
    )
    names = {s.name for s in specs}
    assert not any(n.startswith("ts-typecheck:") for n in names)
    assert "ui-vitest-audits" not in names


@pytest.mark.parametrize(
    ("failing_gate", "timeout_mode"),
    [
        ("ts-typecheck:@orcia/web", False),
        ("ts-typecheck:@orcia/web", True),
        ("ui-vitest-audits", False),
        ("ui-vitest-audits", True),
    ],
)
def test_zero_trust_rejects_worker_claim_on_ts_typecheck_or_ui_audit_failure(
    tmp_path: Path, failing_gate: str, timeout_mode: bool
) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    _add_ts_workspace(repo, with_web=True, audit_files=("a-audit.test.ts",))

    def fake_runner(
        cmd: list[str], _cwd: Path, _env: dict[str, str], timeout_s: int
    ) -> CommandResult:
        is_typecheck = cmd == ["pnpm", "--filter", "@orcia/web", "typecheck"]
        is_audit = "vitest" in cmd
        matched = (failing_gate == "ts-typecheck:@orcia/web" and is_typecheck) or (
            failing_gate == "ui-vitest-audits" and is_audit
        )
        if matched:
            if timeout_mode:
                raise subprocess.TimeoutExpired(cmd, timeout_s, output="partial", stderr="late")
            return CommandResult(returncode=1, stdout="ts fail", stderr="err")
        return _ok_gate_result(cmd)

    verdict = run_deterministic_gates(
        env_info,
        profile="post-worker",
        touched_files=["apps/web/src/App.tsx"],
        worker_finish={"passed": True},
        verdict_path=tmp_path / "v_ts.json",
        runner=fake_runner,
    )
    assert verdict.passed is False
    assert verdict.worker_claim_passed is True
    assert verdict.worker_claim_contradicted is True
    rec = next(c for c in verdict.checks if c.name == failing_gate)
    assert rec.passed is False
    assert rec.timed_out is timeout_mode
    assert rec.exit_code == (124 if timeout_mode else 1)


@pytest.mark.parametrize(("env_val", "expected"), [(None, "1000"), ("250", "250")])
def test_debug_print_limit_default_and_override(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    env_val: str | None,
    expected: str,
) -> None:
    repo, env_info = _make_gate_repo(tmp_path)
    _add_ts_workspace(repo, with_web=True, audit_files=("a-audit.test.ts",))
    if env_val is None:
        monkeypatch.delenv("DEBUG_PRINT_LIMIT", raising=False)
    else:
        monkeypatch.setenv("DEBUG_PRINT_LIMIT", env_val)
    seen_limits: list[str | None] = []

    def fake_runner(
        cmd: list[str], _cwd: Path, env: dict[str, str], _timeout_s: int
    ) -> CommandResult:
        seen_limits.append(env.get("DEBUG_PRINT_LIMIT"))
        return _ok_gate_result(cmd)

    verdict = run_deterministic_gates(
        env_info,
        profile="post-worker",
        touched_files=["apps/web/src/App.tsx"],
        verdict_path=tmp_path / "v_env.json",
        runner=fake_runner,
    )
    assert verdict.passed is True
    assert seen_limits
    assert all(val == expected for val in seen_limits)
