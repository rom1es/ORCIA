"""Unit tests for `agent_check` CLI and Stage 1/2/3 execution behavior."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from scripts.agent_check import main as cli_main
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.receipts import (
    compute_code_digest,
    compute_worktree_digest,
    receipt_path_for,
)
from scripts.agent_check_lib.runner_exec import CommandResult
from scripts.agent_check_lib.stage_full_helpers import (
    build_pg18_pytest_args,
    resolve_pg18_workers,
)
from scripts.agent_check_lib.stages import run_stage_full, run_stage_static


def _make_fake_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\npythonpath = ["packages/orcia-core/src", "."]\n',
        encoding="utf-8",
    )
    (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
    (repo / "package.json").write_text('{"scripts": {"site:check": "echo ok"}}\n', encoding="utf-8")
    (repo / "scripts" / "agent_check_lib").mkdir(parents=True)
    (repo / "scripts" / "agent_check.py").write_text("# runner\n", encoding="utf-8")
    (repo / "scripts" / "agent_check_lib" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "scripts" / "check_implementation_docs.py").write_text("# docs\n", encoding="utf-8")
    (repo / "packages" / "orcia-core" / "src").mkdir(parents=True)
    (repo / "packages" / "orcia-core" / "src" / "sample.py").write_text("x=1\n", encoding="utf-8")
    (repo / "apps" / "web" / "src").mkdir(parents=True)
    (repo / "apps" / "web" / "package.json").write_text(
        '{"name": "@orcia/web"}\n', encoding="utf-8"
    )
    (repo / "apps" / "web" / "src" / "App.tsx").write_text(
        "export const A = 1;\n", encoding="utf-8"
    )
    return repo


def _fake_env(repo: Path) -> ToolchainEnv:
    return ToolchainEnv(
        repo_root=repo,
        venv_dir=repo / ".venv",
        python_bin=Path("/usr/bin/python3"),
        ruff_bin=Path("/usr/bin/ruff"),
        mypy_bin=Path("/usr/bin/mypy"),
        lint_imports_bin=Path("/usr/bin/lint-imports"),
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(repo),
    )


def test_cli_rejects_maxfail_on_full_stage() -> None:
    with pytest.raises(SystemExit) as exc_info:
        cli_main(["full", "--maxfail", "2"])
    assert exc_info.value.code == 2


def test_stage_static_autofixes_writes_post_fix_receipt_and_skips_repeat(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _make_fake_repo(tmp_path)
    env_info = _fake_env(repo)
    executed_cmds: list[list[str]] = []

    def fake_exec(cmd: list[str], cwd: Path, env: dict[str, str]) -> CommandResult:
        executed_cmds.append(cmd)
        if "ruff" in cmd[0] and "format" in cmd and "--check" not in cmd:
            target = repo / "packages" / "orcia-core" / "src" / "sample.py"
            target.write_text("x = 1\n", encoding="utf-8")
        return CommandResult(returncode=0, stdout="", stderr="")

    touched = ["packages/orcia-core/src/sample.py", "apps/web/src/App.tsx"]
    with (
        patch("scripts.agent_check_lib.stages._run_cmd", side_effect=fake_exec),
        patch("scripts.agent_check_lib.static_gates.run_cmd", side_effect=fake_exec),
    ):
        rc1 = run_stage_static(env_info, touched_files=touched, no_skip=False)
        out1 = capsys.readouterr().out
        assert rc1 == 0
        assert "AUTOFIXED: packages/orcia-core/src/sample.py" in out1
        assert "WARN [static]: .secrets.baseline absent" in out1
        assert "PASS [static]:" in out1
        assert all("--unsafe-fixes" not in c for c in executed_cmds)
        assert any("lint" in c and "@orcia/web" in c for c in executed_cmds)
        assert any("typecheck" in c and "@orcia/web" in c for c in executed_cmds)
        assert not any("site:check" in c for c in executed_cmds)

        post_digest = compute_worktree_digest(repo, env_info)
        executed_cmds.clear()
        rc2 = run_stage_static(env_info, touched_files=touched, no_skip=False)
        out2 = capsys.readouterr().out
        assert rc2 == 0
        assert f"SKIP [static]: receipt {post_digest[:12]}" in out2
        assert executed_cmds == []


def test_stage_full_runs_unit_esc_vitest_docs_and_site_check_and_skips_unit_vitest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _make_fake_repo(tmp_path)
    env_info = _fake_env(repo)
    cmds: list[list[str]] = []

    def fake_exec(cmd: list[str], cwd: Path, env: dict[str, str]) -> CommandResult:
        cmds.append(cmd)
        return CommandResult(returncode=0, stdout="", stderr="")

    with (
        patch("scripts.agent_check_lib.runner_exec.run_cmd", side_effect=fake_exec),
        patch("scripts.agent_check_lib.stages._run_cmd", side_effect=fake_exec),
    ):
        rc1 = run_stage_full(env_info, no_skip=False)
        out1 = capsys.readouterr().out
        assert rc1 == 0
        assert "PASS [full-unit]:" in out1
        assert "PASS [full-vitest]:" in out1
        assert "PASS [full-docs-site]:" in out1
        assert any("check_implementation_docs.py" in " ".join(c) for c in cmds)
        assert any("site:check" in c for c in cmds)

        cmds.clear()
        rc2 = run_stage_full(env_info, no_skip=False)
        out2 = capsys.readouterr().out
        assert rc2 == 0
        assert "SKIP [full-unit]: receipt" in out2
        assert "SKIP [full-vitest]: receipt" in out2
        # Non-skippable evals+security+contract and docs/site still execute
        assert any("tests/evals" in c for c in cmds)
        assert any("site:check" in c for c in cmds)


def test_stage_full_removes_coverage_xml_on_full_unit_and_pytest_failure(tmp_path: Path) -> None:
    """Remove `.agent_check/coverage.xml` fail-closed whenever Stage 3 pytest fails."""
    repo = _make_fake_repo(tmp_path)
    env_info = _fake_env(repo)
    cov_xml = repo / ".agent_check" / "coverage.xml"
    cov_xml.parent.mkdir(parents=True, exist_ok=True)
    cov_xml.write_text("<coverage/>\n", encoding="utf-8")

    def failing_unit(*_args: object, **_kwargs: object) -> tuple[int, str]:
        cov_xml.write_text("<coverage partial='1'/>\n", encoding="utf-8")
        return 1, "FAIL [full-unit]: 1 failed"

    with patch("scripts.agent_check_lib.stages.run_pytest_suite", side_effect=failing_unit):
        rc_unit = run_stage_full(env_info, no_skip=True)
    assert rc_unit == 1
    assert not cov_xml.exists()

    cov_xml.write_text("<coverage/>\n", encoding="utf-8")
    with (
        patch(
            "scripts.agent_check_lib.stages.resolve_impacted_pg18_tests",
            return_value=["tests/integration/api/test_pg.py"],
        ),
        patch(
            "scripts.agent_check_lib.stages.run_pytest_suite",
            side_effect=[(0, "PASS unit"), (0, "PASS esc"), (1, "FAIL pg18")],
        ),
    ):
        rc_pg = run_stage_full(env_info, no_skip=True)
    assert rc_pg == 1
    assert not cov_xml.exists()


def test_stage_full_base_rev_granular_receipts_and_coupled_bundle_fail_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """REQ-07/INV-2/INV-3: granular `(code_digest, base_rev, cov_sha256)` reuse & fail-closed."""
    repo = _make_fake_repo(tmp_path)
    env_info = _fake_env(repo)
    cov_xml = repo / ".agent_check" / "coverage.xml"
    digest = compute_code_digest(repo, env_info)
    pg18_target = "tests/integration/api/test_pg.py"
    suite_calls: list[tuple[str, bool]] = []
    dc_calls = 0

    def fake_pytest(
        _env: ToolchainEnv, *, stage: str, coverage_parallel: bool = False, **_kw: object
    ) -> tuple[int, str]:
        suite_calls.append((stage, coverage_parallel))
        return 0, f"PASS [{stage}]"

    def fake_diff_cover(*_args: object, **_kwargs: object) -> tuple[int, str]:
        nonlocal dc_calls
        dc_calls += 1
        cov_xml.parent.mkdir(parents=True, exist_ok=True)
        cov_xml.write_text("<coverage valid='1'/>\n", encoding="utf-8")
        return 0, "PASS [full-diff-cover]"

    with (
        patch("scripts.agent_check_lib.stages.build_diff_cover_patch", return_value=True),
        patch(
            "scripts.agent_check_lib.stages.resolve_impacted_pg18_tests",
            return_value=[pg18_target],
        ),
        patch("scripts.agent_check_lib.stages.run_pytest_suite", side_effect=fake_pytest),
        patch(
            "scripts.agent_check_lib.stages.run_combined_diff_cover", side_effect=fake_diff_cover
        ),
        patch("scripts.agent_check_lib.stages.run_full_vitest_and_docs", return_value=0),
    ):
        assert run_stage_full(env_info, no_skip=False, base_rev="revA", skip_docs_site=True) == 0
        assert suite_calls == [("full-unit", True), ("full", True), ("full-pg18", True)]
        assert dc_calls == 1
        capsys.readouterr()

        pg18_data = json.loads(receipt_path_for(repo, "full-pg18", digest).read_text())
        dc_data = json.loads(receipt_path_for(repo, "full-diff-cover", digest).read_text())
        assert pg18_data["base_rev"] == "revA"
        assert dc_data["base_rev"] == "revA"
        assert isinstance(pg18_data["coverage_xml_sha256"], str)
        assert pg18_data["coverage_xml_sha256"] == dc_data["coverage_xml_sha256"]

        # Exact (digest, base_rev="revA", coverage_xml_sha256) skips coupled bundle, keeps ESC.
        suite_calls.clear()
        assert run_stage_full(env_info, no_skip=False, base_rev="revA", skip_docs_site=True) == 0
        assert suite_calls == [("full", False)]
        assert dc_calls == 1
        out_skip = capsys.readouterr().out
        assert "SKIP [full-unit]:" in out_skip
        assert "SKIP [full-pg18]:" in out_skip

        # Different base_rev fails closed and re-runs the entire coupled bundle.
        suite_calls.clear()
        assert run_stage_full(env_info, no_skip=False, base_rev="revB", skip_docs_site=True) == 0
        assert suite_calls == [("full-unit", True), ("full", True), ("full-pg18", True)]
        assert dc_calls == 2
        capsys.readouterr()

        # Tampered coverage.xml fails closed (coupled unit + pg18 + diff-cover).
        cov_xml.write_text("<coverage tampered='1'/>\n", encoding="utf-8")
        suite_calls.clear()
        assert run_stage_full(env_info, no_skip=False, base_rev="revB", skip_docs_site=True) == 0
        assert suite_calls == [("full-unit", True), ("full", True), ("full-pg18", True)]
        assert dc_calls == 3

        # Missing coverage.xml fails closed.
        cov_xml.unlink()
        suite_calls.clear()
        assert run_stage_full(env_info, no_skip=False, base_rev="revB", skip_docs_site=True) == 0
        assert suite_calls == [("full-unit", True), ("full", True), ("full-pg18", True)]
        assert dc_calls == 4

        # Missing full-pg18 receipt must re-run unit+pg18 together (never skip unit alone).
        receipt_path_for(repo, "full-pg18", digest).unlink()
        suite_calls.clear()
        assert run_stage_full(env_info, no_skip=False, base_rev="revB", skip_docs_site=True) == 0
        assert suite_calls == [("full-unit", True), ("full", True), ("full-pg18", True)]
        assert dc_calls == 5

        # Legacy full-diff-cover receipt missing `base_rev` fails closed.
        dc_path = receipt_path_for(repo, "full-diff-cover", digest)
        dc_path.write_text(
            json.dumps({"stage": "full-diff-cover", "digest": digest, "summary": "legacy"}),
            encoding="utf-8",
        )
        suite_calls.clear()
        assert run_stage_full(env_info, no_skip=False, base_rev="revB", skip_docs_site=True) == 0
        assert suite_calls == [("full-unit", True), ("full", True), ("full-pg18", True)]
        assert dc_calls == 6

        # `--no-skip` bypasses all receipts.
        suite_calls.clear()
        assert run_stage_full(env_info, no_skip=True, base_rev="revB", skip_docs_site=True) == 0
        assert suite_calls == [("full-unit", True), ("full", True), ("full-pg18", True)]
        assert dc_calls == 7


def test_stage_full_adaptive_bounded_pg18_workers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-08/INV-4: adaptive PG18 workers (`4`/`6`) and strict `1 <= n <= 8` clamping."""
    assert resolve_pg18_workers(10, env={}) == 4
    assert resolve_pg18_workers(23, env={}) == 4
    assert resolve_pg18_workers(24, env={}) == 6
    assert resolve_pg18_workers(40, env={}) == 6
    assert resolve_pg18_workers(10, env={"ORCIA_PG18_WORKERS": "0"}) == 1
    assert resolve_pg18_workers(10, env={"ORCIA_PG18_WORKERS": "-3"}) == 1
    assert resolve_pg18_workers(10, env={"ORCIA_PG18_WORKERS": "6"}) == 6
    assert resolve_pg18_workers(40, env={"ORCIA_PG18_WORKERS": "16"}) == 8
    assert resolve_pg18_workers(40, env={"ORCIA_PG18_WORKERS": "auto"}) == 6
    assert build_pg18_pytest_args(1, env={"ORCIA_PG18_WORKERS": "6"}) == [
        "-m",
        "not contract_fuzz and not perf and not eval_live",
    ]
    assert "-n" in build_pg18_pytest_args(10, env={})

    repo = _make_fake_repo(tmp_path)
    env_info = _fake_env(repo)

    def _run_with(count: int, env_val: str | None) -> tuple[list[str], bool]:
        if env_val is None:
            monkeypatch.delenv("ORCIA_PG18_WORKERS", raising=False)
        else:
            monkeypatch.setenv("ORCIA_PG18_WORKERS", env_val)
        recorded: dict[str, tuple[list[str], bool]] = {}

        def fake_pytest(
            _env: ToolchainEnv,
            *,
            stage: str,
            extra_args: list[str] | None = None,
            coverage_parallel: bool = False,
            **_kw: object,
        ) -> tuple[int, str]:
            recorded[stage] = (list(extra_args or []), coverage_parallel)
            return 0, f"PASS [{stage}]"

        targets = [f"tests/integration/api/test_{i}.py" for i in range(count)]
        with (
            patch("scripts.agent_check_lib.stages.build_diff_cover_patch", return_value=False),
            patch(
                "scripts.agent_check_lib.stages.resolve_impacted_pg18_tests",
                return_value=targets,
            ),
            patch("scripts.agent_check_lib.stages.run_pytest_suite", side_effect=fake_pytest),
            patch(
                "scripts.agent_check_lib.stages.run_combined_diff_cover",
                return_value=(0, "PASS"),
            ),
            patch("scripts.agent_check_lib.stages.run_full_vitest_and_docs", return_value=0),
        ):
            assert run_stage_full(env_info, no_skip=True, skip_docs_site=True) == 0
        return recorded["full-pg18"]

    for count, env_val, expected_n in [
        (10, None, "4"),
        (40, None, "6"),
        (40, "0", "1"),
        (10, "6", "6"),
        (40, "16", "8"),
    ]:
        extra_args, cov_par = _run_with(count, env_val)
        assert cov_par is True
        assert extra_args[:2] == ["-n", expected_n]
