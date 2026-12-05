"""Hermetic 0-LLM-token Golden Defects parity gate (`GD-01`..`GD-15`) for Phase 3B."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from scripts.agent_check_lib import budgets, coverage_gate, gate_contracts, gate_runner
from scripts.agent_check_lib.runner_exec import CommandResult
from scripts.lint_tests import run_ratchet
from scripts.preflight_story_scope import main as preflight_main
from tests.unit.tooling._golden_defects_fixtures import (
    cobertura_xml_for_module,
    init_git_repo,
    make_dummy_toolchain_env,
    seed_gd08_git_diff_and_xml,
    valid_ad17_plan_markdown,
    write_file,
)

from scripts import check_agent_rules, generate_story_tlr, lint_agent_governance, lint_spine


def test_gd01_zero_assertion_python_test(tmp_path: Path) -> None:
    write_file(tmp_path / "tests" / "unit" / "test_empty.py", "def test_noop():\n    x = 1 + 1\n")
    rc, lines = run_ratchet(tmp_path, tmp_path / "ratchet.json", strict=True, diff_text="")
    output = "\n".join(lines)
    assert rc == 1
    assert "[no-assertion]" in output
    assert "tests/unit/test_empty.py::test_noop" in output


def test_gd02_over_mocked_python_test(tmp_path: Path) -> None:
    mocks = "\n".join(f"    m{i} = MagicMock()" for i in range(12))
    body = (
        f"from unittest.mock import MagicMock\n\ndef test_many_mocks():\n{mocks}\n    assert True\n"
    )
    write_file(tmp_path / "tests" / "unit" / "test_mocks.py", body)
    rc, lines = run_ratchet(tmp_path, tmp_path / "ratchet.json", strict=True, diff_text="")
    output = "\n".join(lines)
    assert rc == 1
    assert "[over-mocked]" in output
    assert "exceeds 10 mocks" in output


def test_gd03_coverage_padding_file_and_function(tmp_path: Path) -> None:
    write_file(
        tmp_path / "tests" / "unit" / "test_foo_cov.py",
        "def test_x_for_90_coverage():\n    assert True\n",
    )
    rc, lines = run_ratchet(tmp_path, tmp_path / "ratchet.json", strict=True, diff_text="")
    output = "\n".join(lines)
    assert rc == 1
    assert "[coverage-padding]" in output
    assert "tests/unit/test_foo_cov.py" in output
    assert "test_x_for_90_coverage" in output


def test_gd04_removed_assertions_in_diff(tmp_path: Path) -> None:
    write_file(tmp_path / "tests" / "unit" / "test_calc.py", "def test_add():\n    assert 1 == 1\n")
    patch = (
        "diff --git a/tests/unit/test_calc.py b/tests/unit/test_calc.py\n"
        "--- a/tests/unit/test_calc.py\n"
        "+++ b/tests/unit/test_calc.py\n"
        "@@ -2 +2 @@ def test_add():\n"
        "-    assert res == 1\n"
        "+    res = 1\n"
    )
    rc, lines = run_ratchet(tmp_path, tmp_path / "ratchet.json", strict=True, diff_text=patch)
    assert rc == 1
    assert "[removed-assert]" in "\n".join(lines)


def test_gd05_unguarded_fastapi_workspace_route(tmp_path: Path) -> None:
    write_file(
        tmp_path / "apps" / "api" / "src" / "orcia_api" / "routers" / "items.py",
        "from fastapi import APIRouter\n"
        "router = APIRouter()\n\n"
        '@router.get("/workspaces/{workspace_id}/items")\n'
        "def list_items(workspace_id: str) -> list[str]:\n"
        "    return []\n",
    )
    rc, lines = run_ratchet(tmp_path, tmp_path / "ratchet.json", strict=True, diff_text="")
    assert rc == 1
    assert "[unguarded-route]" in "\n".join(lines)


def test_gd06_playwright_e2e_hygiene(tmp_path: Path) -> None:
    write_file(
        tmp_path / "apps" / "web" / "e2e" / "flow.spec.ts",
        'test.only("focus", async ({ page }) => {\n'
        "  await page.waitForTimeout(500);\n"
        "});\n"
        'test.skip("untracked skip", async () => {});\n',
    )
    rc, lines = run_ratchet(tmp_path, tmp_path / "ratchet.json", strict=True, diff_text="")
    output = "\n".join(lines)
    assert rc == 1
    assert "[e2e-sleep]" in output
    assert "[e2e-only]" in output
    assert "[e2e-skip]" in output


def test_gd07_slow_unit_test_budget(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    xml_body = (
        "<testsuite><testcase classname='tests.unit.test_slow' "
        "name='test_hang' time='1.45'/></testsuite>\n"
    )
    junit_xml = write_file(tmp_path / "junit.xml", xml_body)
    slow = budgets.parse_slow_unit_tests(junit_xml, max_duration_s=1.0)
    assert slow == [("tests.unit.test_slow::test_hang", 1.45)]

    def _fake_run_cmd(cmd: list[str], cwd: Path, env: dict[str, str]) -> CommandResult:
        for arg in cmd:
            if arg.startswith("--junitxml="):
                Path(arg.split("=", 1)[1]).write_text(xml_body, encoding="utf-8")
        return CommandResult(0, "", "")

    monkeypatch.setattr(budgets, "run_cmd", _fake_run_cmd)
    cfg = budgets.BudgetConfig(120.0, 45.0, 1.0, frozenset())
    rc, digest = budgets._run_raw_budget_suite(
        make_dummy_toolchain_env(tmp_path),
        suite_key="tests/unit",
        targets=["tests/unit"],
        extra_args=[],
        check_slow_tests=True,
        config=cfg,
    )
    assert rc == 1
    assert "SLOW (1.45s > 1.0s): tests.unit.test_slow::test_hang" in digest


def test_gd08_diff_cover_below_80_percent(tmp_path: Path) -> None:
    patch_path, xml_path = seed_gd08_git_diff_and_xml(tmp_path)
    assert coverage_gate.build_diff_cover_patch(tmp_path, out_path=patch_path) is True
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "diff_cover.diff_cover_tool",
            str(xml_path),
            "--diff-file",
            str(patch_path),
            "--fail-under=80",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    combined = proc.stdout + proc.stderr
    assert proc.returncode == 1
    assert "Coverage: 40%" in combined
    assert "below 80%" in combined


def test_gd09_tier1_hardened_module_below_80_branch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    xml_path = write_file(
        tmp_path / "tier1.xml",
        cobertura_xml_for_module(filename="orcia_api/routers/auth.py", rate="0.65"),
    )
    rc = coverage_gate.main(
        ["--xml", str(xml_path), "--mode", "enforce", "--enforce-domain", "auth_iam"]
    )
    out = capsys.readouterr().out
    assert rc == 1
    assert "FAIL" in out
    assert "orcia_api/routers/auth.py" in out
    assert "65.0%" in out
    assert "80.0%" in out


def test_gd10_always_on_rule_byte_caps(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo_a = tmp_path / "case_a"
    write_file(repo_a / "AGENTS.md", "a" * 4200)
    assert check_agent_rules.main(["--root", str(repo_a)]) == 1
    out_a = capsys.readouterr().out
    assert "FAIL [rules-lint]" in out_a
    assert "exceeds 4,096 B" in out_a

    repo_b = tmp_path / "case_b"
    write_file(repo_b / "AGENTS.md", "b" * 2000)
    write_file(repo_b / ".agents" / "rules" / "extra.md", "c" * 19000)
    assert check_agent_rules.main(["--root", str(repo_b)]) == 1
    out_b = capsys.readouterr().out
    assert "FAIL [rules-lint]" in out_b
    assert "exceeds 20,480 B" in out_b


def test_gd11_spine_duplicate_ad_and_unpinned_stack(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_file(
        tmp_path / "ARCHITECTURE-SPINE.md",
        "## Stack\n| Name | Version |\n| --- | --- |\n| FastAPI |  |\n\n"
        "### AD-1 First\nBinds: api\nPrevents: drift\nRule: R1\n\n"
        "### AD-1 Duplicate\nBinds: api\nPrevents: drift\nRule: R2\n",
    )
    assert lint_spine.main(["--workspace", str(tmp_path)]) == 0
    stdout = capsys.readouterr().out
    payload = json.loads(stdout)
    assert payload["ok"] is False
    categories = {f["category"] for f in payload["findings"]}
    assert {"ad_id", "version_pin"} <= categories

    gated = gate_contracts.validate_gate_result("lint-spine", CommandResult(0, stdout, ""))
    assert gated.returncode == 1
    assert "lint-spine failed" in gated.stderr


def test_gd12_preflight_phantom_path_and_oversize(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    story_a = write_file(tmp_path / "story_a.md", "Update `apps/api/missing.py`.\n")
    assert preflight_main(["--root", str(tmp_path), "--story", str(story_a)]) == 1
    payload_a = json.loads(capsys.readouterr().out)
    assert payload_a["passed"] is False
    assert payload_a["missing_paths"] == ["apps/api/missing.py"]

    paths = [f"packages/core/f_{i}.py" for i in range(16)]
    for rel in paths:
        write_file(tmp_path / rel, "x = 1\n")
    story_b = write_file(tmp_path / "story_b.md", "\n".join(f"- `{p}`" for p in paths) + "\n")
    assert preflight_main(["--root", str(tmp_path), "--story", str(story_b)]) == 1
    payload_b = json.loads(capsys.readouterr().out)
    assert payload_b["passed"] is False
    assert "Scope 16 > 15" in payload_b["reason"]


def test_gd13_worker_claim_contradiction(tmp_path: Path) -> None:
    def _failing_stub(
        cmd: list[str], cwd: Path, env: dict[str, str], timeout_s: int
    ) -> CommandResult:
        return CommandResult(1, "", "deterministic check failed")

    verdict = gate_runner.run_deterministic_gates(
        make_dummy_toolchain_env(tmp_path),
        profile="post-worker",
        touched_files=["packages/orcia-core/x.py"],
        worker_finish={"passed": True},
        runner=_failing_stub,
    )
    assert verdict.passed is False
    assert verdict.worker_claim_passed is True
    assert verdict.worker_claim_contradicted is True
    persisted = json.loads((tmp_path / ".agent_check" / "gate_verdict.json").read_text("utf-8"))
    assert persisted["passed"] is False
    assert persisted["worker_claim_contradicted"] is True


def test_gd14_governance_threshold_drift(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_file(tmp_path / "AGENTS.md", "# Rules\ndiff-cover >= 85%\n")
    write_file(tmp_path / ".github" / "workflows" / "ci.yml", "run: diff-cover --fail-under=85\n")
    write_file(
        tmp_path / "_bmad" / "custom" / "rules.toml",
        '[[rules]]\nmatch = "bmad-build"\n'
        '[rules.workflow]\npersistent_facts = ["diff-cover >= 85%"]\n',
    )
    rc = lint_agent_governance.main(["--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 1
    assert "FAIL [governance-lint]" in out
    assert "85% contradicts 80%" in out
    assert "AGENTS.md" in out
    assert ".github/workflows/ci.yml" in out
    assert "_bmad/custom/rules.toml" in out


def test_gd15_generate_story_tlr_fail_closed_on_bad_verdict(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    base_rev = init_git_repo(tmp_path)
    plan_path = write_file(tmp_path / "story-demo-plan.md", valid_ad17_plan_markdown(base_rev))
    out_tlr = tmp_path / "docs" / "implementation-artifacts" / "tech-lead-reports" / "tlr.md"

    verdict_fail = write_file(
        tmp_path / "verdict_fail.json",
        json.dumps({"profile": "pre-merge", "passed": False, "worker_claim_contradicted": False}),
    )
    rc_fail = generate_story_tlr.main(
        [
            "--repo-root",
            str(tmp_path),
            "--plan",
            str(plan_path),
            "--gate-verdict",
            str(verdict_fail),
            "--out",
            str(out_tlr),
        ]
    )
    assert rc_fail == 1
    assert "passed != true" in capsys.readouterr().err
    assert not out_tlr.exists()

    verdict_contra = write_file(
        tmp_path / "verdict_contra.json",
        json.dumps({"profile": "pre-merge", "passed": True, "worker_claim_contradicted": True}),
    )
    rc_contra = generate_story_tlr.main(
        [
            "--repo-root",
            str(tmp_path),
            "--plan",
            str(plan_path),
            "--gate-verdict",
            str(verdict_contra),
            "--out",
            str(out_tlr),
        ]
    )
    assert rc_contra == 1
    assert "worker_claim_contradicted == true" in capsys.readouterr().err
    assert not out_tlr.exists()
