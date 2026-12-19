"""Unit tests for Story 2 `budget --no-skip` wiring and `pre-merge` fast-verdict reuse."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
import scripts.agent_check as agent_check
from scripts.agent_check_lib.close_story import run_close_story
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.gate_contracts import PRE_MERGE_OPTIONAL_SCRIPTS
from scripts.agent_check_lib.gate_fast_verdict import (
    COVERAGE_GATE_NAMES,
    DEFAULT_FAST_VERDICT_REL,
)
from scripts.agent_check_lib.gate_runner import run_deterministic_gates
from scripts.agent_check_lib.receipts import compute_worktree_digest
from scripts.agent_check_lib.runner_exec import CommandResult
from scripts.tlr_generator_lib.lineage import load_and_validate_gate_verdict
from scripts.tlr_generator_lib.renderer import _format_gate_metrics


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True)
    return proc.stdout.strip()


def _init_gate_git_repo(tmp_path: Path) -> tuple[Path, ToolchainEnv, str, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "test@orcia.local")
    _git(repo, "config", "user.name", "ORCIA Test")

    (repo / ".gitignore").write_text(".agent_check/\n.venv/\n", encoding="utf-8")
    (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
    (repo / "docs" / "architecture").mkdir(parents=True)
    (repo / "docs" / "architecture" / "ARCHITECTURE-SPINE.md").write_text(
        "# Spine\n", encoding="utf-8"
    )
    (repo / ".venv" / "bin").mkdir(parents=True)
    for tool in ("ruff", "mypy", "lint-imports"):
        (repo / ".venv" / "bin" / tool).write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    node_exe = repo / ".venv" / "bin" / "node"
    node_exe.write_text("#!/bin/sh\necho v22.0.0\n", encoding="utf-8")
    node_exe.chmod(0o755)
    sp = repo / ".venv" / "lib" / "python3.12" / "site-packages"
    (sp / "ruff-0.8.0.dist-info").mkdir(parents=True)
    (sp / "ruff-0.8.0.dist-info" / "METADATA").write_text(
        "Name: ruff\nVersion: 0.8.0\n", encoding="utf-8"
    )

    optional_paths = [rel for _, rel, _ in PRE_MERGE_OPTIONAL_SCRIPTS]
    for rel in (
        "scripts/lint_tests.py",
        "scripts/lint_spine.py",
        "scripts/agent_check_lib/coverage_gate.py",
        "tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py",
        "tests/unit/test_integration_no_manual_app_state_audit.py",
        "packages/orcia-core/src/mod.py",
        *optional_paths,
    ):
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# v1\n", encoding="utf-8")

    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "base")
    base_sha = _git(repo, "rev-parse", "HEAD")

    (repo / "packages" / "orcia-core" / "src" / "mod.py").write_text("X = 2\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "story edit 1")

    (repo / "packages" / "orcia-core" / "src" / "mod.py").write_text("X = 3\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "story edit 2")

    cov_xml = repo / ".agent_check" / "coverage.xml"
    cov_xml.parent.mkdir(parents=True, exist_ok=True)
    cov_xml.write_text("<coverage line-rate='1.0' branch-rate='1.0'/>\n", encoding="utf-8")

    env_info = ToolchainEnv(
        repo_root=repo,
        venv_dir=repo / ".venv",
        python_bin=Path(sys.executable),
        ruff_bin=repo / ".venv" / "bin" / "ruff",
        mypy_bin=repo / ".venv" / "bin" / "mypy",
        lint_imports_bin=repo / ".venv" / "bin" / "lint-imports",
        pnpm_bin="pnpm",
        node_bin=str(node_exe),
        pythonpath=str(repo),
    )
    return repo, env_info, base_sha, cov_xml


def _ok_runner(seen_cmds: list[list[str]]) -> object:
    def _run(cmd: list[str], *_args: object) -> CommandResult:
        seen_cmds.append(cmd)
        joined = " ".join(cmd)
        if "lint_spine.py" in joined:
            return CommandResult(0, json.dumps({"ok": True, "total_findings": 0}), "")
        if "coverage_gate.py" in joined:
            return CommandResult(0, "PASS [coverage-gate]: Tier-1 branch coverage 92.5%", "")
        if "diff_cover.diff_cover_tool" in joined:
            return CommandResult(0, "Coverage: 95.0%", "")
        return CommandResult(0, "ok", "")

    return _run


def _rec_cmd_runner(
    seen_cmds: list[list[str]],
) -> Callable[[list[str], Path, dict[str, str]], CommandResult]:
    def _run(cmd: list[str], *_args: object) -> CommandResult:
        seen_cmds.append(cmd)
        return CommandResult(0, "ok", "")

    return _run


@pytest.mark.parametrize("skip_docs_site", [True, False])
def test_pre_merge_fast_verdict_reuse_preserves_full_checks_and_tlr_parity(
    tmp_path: Path, skip_docs_site: bool
) -> None:
    repo, env_info, base_sha, cov_xml = _init_gate_git_repo(tmp_path)
    expected_total = 15 if skip_docs_site else 17
    expected_fast = expected_total - 2

    # Baseline full run without reuse (reference TLR metrics).
    baseline_cmds: list[list[str]] = []
    baseline_path = tmp_path / f"baseline_{skip_docs_site}.json"
    baseline_verdict = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        base_rev=base_sha,
        skip_docs_site=skip_docs_site,
        coverage_xml_path=cov_xml,
        verdict_path=baseline_path,
        runner=_ok_runner(baseline_cmds),  # type: ignore[arg-type]
    )
    assert baseline_verdict.passed is True
    assert len(baseline_cmds) == expected_total

    # Step 3: pre-merge-fast (`skip_coverage=True`) writes digest-bound fast verdict.
    fast_cmds: list[list[str]] = []
    fast_verdict = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        base_rev=base_sha,
        skip_docs_site=skip_docs_site,
        skip_coverage=True,
        verdict_path=tmp_path / f"fast_{skip_docs_site}.json",
        runner=_ok_runner(fast_cmds),  # type: ignore[arg-type]
    )
    assert fast_verdict.passed is True
    assert len(fast_cmds) == expected_fast
    fast_file = repo / DEFAULT_FAST_VERDICT_REL
    assert fast_file.is_file()
    fast_payload = json.loads(fast_file.read_text(encoding="utf-8"))
    assert fast_payload["worktree_digest"] == compute_worktree_digest(repo, env_info)
    assert fast_payload["base_rev"] == base_sha
    assert fast_payload["skip_docs_site"] is skip_docs_site

    # Step 6: pre-merge with `--reuse-fast-verdict` runs ONLY coverage-gate + diff-cover.
    reused_cmds: list[list[str]] = []
    final_path = repo / ".agent_check" / "gate_verdict.json"
    final_verdict = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        base_rev=base_sha,
        skip_docs_site=skip_docs_site,
        coverage_xml_path=cov_xml,
        verdict_path=final_path,
        reuse_fast_verdict=True,
        runner=_ok_runner(reused_cmds),  # type: ignore[arg-type]
    )
    assert final_verdict.passed is True
    assert final_verdict.reused_fast_verdict is True
    assert len(reused_cmds) == 2
    assert [c.name for c in final_verdict.checks] == [c.name for c in baseline_verdict.checks]

    loaded, errors = load_and_validate_gate_verdict(final_path, allow_partial=False)
    assert errors == [] and loaded is not None
    baseline_loaded, _ = load_and_validate_gate_verdict(baseline_path, allow_partial=False)
    assert _format_gate_metrics(loaded) == _format_gate_metrics(baseline_loaded)
    if not skip_docs_site:
        assert "N/A (not run)" not in "\n".join(_format_gate_metrics(loaded))


_FALLBACK_REASONS = (
    "dirty_file",
    "base_rev_mismatch",
    "skip_docs_site_mismatch",
    "corrupt_json",
    "missing_file",
    "tampered_check_failed",
    "missing_check",
    "command_mismatch",
    "no_skip",
    "prior_step3_failed",
)


@pytest.mark.parametrize("reason", _FALLBACK_REASONS)
def test_pre_merge_fast_verdict_reuse_fails_closed_to_all_checks(
    tmp_path: Path, reason: str
) -> None:
    repo, env_info, base_sha, cov_xml = _init_gate_git_repo(tmp_path)
    step3_ok = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        base_rev=base_sha,
        skip_docs_site=True,
        skip_coverage=True,
        verdict_path=tmp_path / "step3.json",
        runner=_ok_runner([]),  # type: ignore[arg-type]
    )
    assert step3_ok.passed is True

    fast_file = repo / DEFAULT_FAST_VERDICT_REL
    run_base_rev = base_sha
    run_skip_docs = True
    run_no_skip = False

    if reason == "dirty_file":
        (repo / "packages/orcia-core/src/mod.py").write_text("X = 999\n", encoding="utf-8")
    elif reason == "base_rev_mismatch":
        run_base_rev = _git(repo, "rev-parse", "HEAD~1")
    elif reason == "skip_docs_site_mismatch":
        run_skip_docs = False
    elif reason == "corrupt_json":
        fast_file.write_text("{corrupt", encoding="utf-8")
    elif reason == "missing_file":
        fast_file.unlink()
    elif reason in {"tampered_check_failed", "missing_check", "command_mismatch"}:
        data = json.loads(fast_file.read_text(encoding="utf-8"))
        if reason == "tampered_check_failed":
            data["checks"][0]["passed"] = False
        elif reason == "missing_check":
            data["checks"].pop()
        else:
            data["checks"][0]["command"] = ["echo", "tampered"]
        fast_file.write_text(json.dumps(data), encoding="utf-8")
    elif reason == "no_skip":
        run_no_skip = True
    elif reason == "prior_step3_failed":
        failed_step3 = run_deterministic_gates(
            env_info,
            profile="pre-merge",
            base_rev=base_sha,
            skip_docs_site=True,
            skip_coverage=True,
            verdict_path=tmp_path / "step3_fail.json",
            runner=lambda cmd, *_a: (
                CommandResult(1, "E501", "")
                if "check" in cmd and "." in cmd
                else CommandResult(0, "ok", "")
            ),
        )
        assert failed_step3.passed is False and not fast_file.exists()

    step6_cmds: list[list[str]] = []
    verdict = run_deterministic_gates(
        env_info,
        profile="pre-merge",
        base_rev=run_base_rev,
        skip_docs_site=run_skip_docs,
        coverage_xml_path=cov_xml,
        verdict_path=repo / ".agent_check" / "gate_verdict.json",
        reuse_fast_verdict=True,
        no_skip=run_no_skip,
        runner=_ok_runner(step6_cmds),  # type: ignore[arg-type]
    )
    expected_full_count = 15 if run_skip_docs else 17
    assert verdict.passed is True
    assert verdict.reused_fast_verdict is False
    assert len(step6_cmds) == expected_full_count


def test_pre_merge_reuse_missing_cov_xml_fails_closed_and_cli_forwards_no_skip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, env_info, base_sha, cov_xml = _init_gate_git_repo(tmp_path)
    cov_xml.unlink()
    fast_v = run_deterministic_gates(
        env_info, profile="pre-merge", base_rev=base_sha, skip_docs_site=True,
        skip_coverage=True, verdict_path=tmp_path / "fast.json",
        runner=_ok_runner([]),  # type: ignore[arg-type]
    )  # fmt: skip
    assert fast_v.passed is True
    step6_cmds: list[list[str]] = []
    v_missing = run_deterministic_gates(
        env_info, profile="pre-merge", base_rev=base_sha, skip_docs_site=True,
        coverage_xml_path=None, verdict_path=tmp_path / "v_missing.json",
        reuse_fast_verdict=True, runner=_ok_runner(step6_cmds),  # type: ignore[arg-type]
    )  # fmt: skip
    assert v_missing.passed is False and v_missing.reused_fast_verdict is True
    assert step6_cmds == [] and "Missing coverage XML" in (v_missing.failure_reason or "")

    budget_calls: list[dict[str, object]] = []

    def _fake_budget(_env: object, **kw: object) -> int:
        budget_calls.append(kw)
        return 0

    monkeypatch.setattr(agent_check, "run_stage_budget", _fake_budget)
    assert agent_check.main(["budget", "--no-skip"]) == 0
    assert budget_calls == [{"max_unit_test_s": None, "no_skip": True}]

    gate_calls: list[dict[str, object]] = []

    def _fake_gate(_env: object, **kw: object) -> object:
        gate_calls.append(kw)
        meta = {
            "passed": True,
            "profile": "pre-merge",
            "checks": (),
            "verdict_path": "v.json",
            "reused_fast_verdict": bool(kw.get("reuse_fast_verdict")),
        }
        return type("_V", (), meta)()

    monkeypatch.setattr(agent_check, "run_deterministic_gates", _fake_gate)
    assert agent_check.main(["gate", "--profile", "pre-merge", "--reuse-fast-verdict"]) == 0
    assert "reused fast verdict" in capsys.readouterr().out
    assert (
        agent_check.main(["gate", "--profile", "pre-merge", "--reuse-fast-verdict", "--no-skip"])
        == 0
    )
    assert gate_calls[0]["reuse_fast_verdict"] is True
    assert "reuse_fast_verdict" not in gate_calls[1] and gate_calls[1]["no_skip"] is True


def test_close_story_no_skip_propagates_to_budget_full_and_disables_fast_verdict_reuse(
    tmp_path: Path,
) -> None:
    repo, env_info, base_sha, _cov_xml = _init_gate_git_repo(tmp_path)
    plan_dir = repo / "docs" / "implementation-artifacts" / "bmad" / "epic-x"
    plan_dir.mkdir(parents=True)
    plan_path = plan_dir / "story-2-plan.md"
    plan_path.write_text(
        "---\ntitle: 'Story 2'\nticket: '2'\nstatus: built\n"
        f"baseline_revision: '{base_sha}'\n---\n# Plan\n\n## Verification\n\n"
        "### AD-17 Test Delta\n"
        "| Layer | Action | Targets | Justification |\n|---|---|---|---|\n"
        "| L1a | Extend | `tests/unit/a.py` | Unit coverage |\n"
        "| L1b | N/A | none | No UI |\n| L2 | N/A | none | No DB |\n"
        "| L3 | N/A | none | No API |\n| L4 | N/A | none | No eval |\n"
        "| Security | N/A | none | No auth |\n| L5 | N/A | none | No perf |\n",
        encoding="utf-8",
    )

    cmds_default: list[list[str]] = []
    res_default = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="2",
        conv="conv-exec-2",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base_sha,
        env_info=env_info,
        runner=_rec_cmd_runner(cmds_default),
    )
    assert res_default.passed is True
    assert cmds_default[2][1:3] == ["--strict", "packages/orcia-core"]
    assert cmds_default[4][1:] == ["scripts/agent_check.py", "budget"]
    assert "--no-skip" not in cmds_default[5]
    assert "--reuse-fast-verdict" in cmds_default[6]

    cmds_no_skip: list[list[str]] = []
    res_no_skip = run_close_story(
        plan_path=plan_path,
        repo_root=repo,
        story="2",
        conv="conv-exec-2",
        transcripts_dir=str(tmp_path / "no-brain"),
        base_rev=base_sha,
        no_skip=True,
        env_info=env_info,
        runner=_rec_cmd_runner(cmds_no_skip),
    )
    assert res_no_skip.passed is True
    assert cmds_no_skip[2][1:3] == ["--strict", "packages/orcia-core"]
    assert cmds_no_skip[4][1:] == ["scripts/agent_check.py", "budget", "--no-skip"]
    assert "--no-skip" in cmds_no_skip[5]
    assert "--reuse-fast-verdict" not in cmds_no_skip[6]
    assert set(COVERAGE_GATE_NAMES) == {"coverage-gate", "diff-cover"}
