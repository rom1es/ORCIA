"""Unit tests for operational script hygiene and bmad-agent-dev customization overrides."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import ai_lint, generate_db_docs, run_test_audit

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_run_test_audit_routes_output_and_replaces_latest_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out_root = tmp_path / "audits"
    stale_latest = out_root / "latest"
    stale_latest.mkdir(parents=True)
    (stale_latest / "stale.txt").write_text("old\n", encoding="utf-8")

    def fake_run_cmd(
        name: str, cmd: list[str], out_file: Path, **_: object
    ) -> run_test_audit.StepResult:
        out_file.write_text("", encoding="utf-8")
        return run_test_audit.StepResult(name, "OK", 0, 0.0, out_file.name)

    monkeypatch.setattr(run_test_audit, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(run_test_audit, "_run_cmd", fake_run_cmd)

    rc = run_test_audit.main(
        [
            "--out-dir",
            str(out_root),
            "--run-id",
            "test-run",
            "--skip-pytest",
            "--skip-vitest",
            "--skip-playwright",
        ]
    )

    run_dir = out_root / "test-run"
    assert rc == 0
    assert (run_dir / "audit-summary.md").is_file()
    assert (run_dir / "orcia-full-audit-dump.txt").is_file()
    assert not (out_root / "audit-summary.md").exists()
    assert not (out_root / "orcia-full-audit-dump.txt").exists()
    assert stale_latest.is_symlink()
    assert stale_latest.resolve() == run_dir.resolve()
    assert not (stale_latest / "stale.txt").exists()


def test_update_latest_symlink_replaces_existing_symlink(tmp_path: Path) -> None:
    run1 = tmp_path / "run1"
    run2 = tmp_path / "run2"
    run1.mkdir()
    run2.mkdir()
    latest = tmp_path / "latest"
    latest.symlink_to(run1.name)

    run_test_audit._update_latest_symlink(tmp_path, run2)

    assert latest.is_symlink()
    assert latest.resolve() == run2.resolve()


def test_generate_db_docs_resolves_tbls_binary_without_home_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = Path(generate_db_docs.__file__).read_text(encoding="utf-8")
    assert "/home/" not in src

    custom_bin = tmp_path / "custom-tbls"
    custom_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    custom_bin.chmod(0o755)
    monkeypatch.setenv("TBLS_BIN", str(custom_bin))
    assert generate_db_docs.find_tbls_binary() == str(custom_bin)

    monkeypatch.delenv("TBLS_BIN", raising=False)
    monkeypatch.setattr(generate_db_docs, "BASE_DIR", tmp_path)
    monkeypatch.setattr(os.path, "expanduser", lambda _: str(tmp_path / "missing-tbls"))
    orig_isfile = os.path.isfile
    monkeypatch.setattr(
        os.path,
        "isfile",
        lambda path: False if path == "/usr/local/bin/tbls" else orig_isfile(path),
    )
    monkeypatch.setattr(shutil, "which", lambda name: "/opt/bin/tbls" if name == "tbls" else None)
    assert generate_db_docs.find_tbls_binary() == "/opt/bin/tbls"

    monkeypatch.setattr(shutil, "which", lambda _name: None)
    assert generate_db_docs.find_tbls_binary() == "tbls"


def test_ai_lint_get_git_diff_exclusions_and_fail_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    recorded_cmds: list[list[str]] = []

    def fake_check_output(cmd: list[str], **_: object) -> str:
        recorded_cmds.append(cmd)
        return "" if "--cached" in cmd else "diff --git a/app.py b/app.py\n+x = 1\n"

    monkeypatch.setattr(subprocess, "check_output", fake_check_output)
    diff = ai_lint.get_git_diff()

    assert diff is not None
    assert "app.py" in diff
    assert len(recorded_cmds) == 2
    expected_tail = list(ai_lint.DIFF_PATHSPECS)
    assert expected_tail[:2] == ["--", "."]
    for excluded in (
        ":!packages/api-client/src/generated/*",
        ":!packages/api-client/openapi.json",
        ":!pnpm-lock.yaml",
        ":!uv.lock",
        ":!docs/site-catalog/*",
        ":!apps/web/dist/*",
    ):
        assert excluded in expected_tail
    assert recorded_cmds[0] == ["git", "diff", "--cached", *expected_tail]
    assert recorded_cmds[1] == ["git", "diff", *expected_tail]

    def failing_check_output(*_args: object, **_kwargs: object) -> str:
        raise subprocess.CalledProcessError(128, ["git", "diff"])

    monkeypatch.setattr(subprocess, "check_output", failing_check_output)
    assert ai_lint.get_git_diff() is None
    assert "Git diff error:" in capsys.readouterr().err

    monkeypatch.setattr(ai_lint, "BASE_DIR", tmp_path)
    monkeypatch.setattr(ai_lint, "AI_MODE", "GEMINI")
    monkeypatch.setattr(
        ai_lint,
        "ask_gemini",
        lambda *_a: pytest.fail("ask_gemini must not be called on git error"),
    )
    assert ai_lint.main() == 1
    assert not (tmp_path / "IA_REVIEW.md").exists()


def test_ai_lint_gemini_model_override_in_ask_gemini_and_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    used_models: list[str] = []

    class FakeModels:
        def generate_content(self, *, model: str, contents: str) -> SimpleNamespace:
            used_models.append(model)
            return SimpleNamespace(text="review-ok")

    fake_genai = SimpleNamespace(Client=lambda api_key: SimpleNamespace(models=FakeModels()))
    fake_google = SimpleNamespace(genai=fake_genai)
    monkeypatch.setitem(sys.modules, "google", fake_google)
    monkeypatch.setitem(sys.modules, "google.genai", fake_genai)
    monkeypatch.setattr(ai_lint, "GEMINI_API_KEY", "test-key")

    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    assert ai_lint.ask_gemini("diff", "prompt") == "review-ok"
    assert used_models[-1] == "gemini-2.5-flash"

    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-pro")
    assert ai_lint.ask_gemini("diff", "prompt") == "review-ok"
    assert used_models[-1] == "gemini-2.5-pro"

    monkeypatch.setattr(ai_lint, "BASE_DIR", tmp_path)
    monkeypatch.setattr(ai_lint, "AI_MODE", "GEMINI")
    monkeypatch.setattr(ai_lint, "get_git_diff", lambda: "diff --git a/x.py b/x.py\n+x = 1\n")
    monkeypatch.setattr(ai_lint, "ask_gemini", lambda _d, _p: "LGTM")

    assert ai_lint.main() == 0
    out = capsys.readouterr().out
    assert "[IA] Model: gemini-2.5-pro" in out
    assert (tmp_path / "IA_REVIEW.md").is_file()


def test_bmad_v7_scripts_hygiene_and_zero_retired_v6_references() -> None:
    cfg_proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "_bmad" / "scripts" / "resolve_config.py"),
            "--project-root",
            str(REPO_ROOT),
            "--no-workspace",
            "--check",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert cfg_proc.returncode == 0, cfg_proc.stderr
    cfg_data = json.loads(cfg_proc.stdout)
    assert cfg_data["ok"] is True
    assert cfg_data["errors"] == []

    for skill_name in ("bmad-build", "bmad-agent-dev"):
        cust_proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "_bmad" / "scripts" / "resolve_customization.py"),
                "--project-root",
                str(REPO_ROOT),
                "--no-workspace",
                "--skill",
                str(REPO_ROOT / ".agents" / "skills" / skill_name),
                "--check",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert cust_proc.returncode == 0, cust_proc.stderr
        cust_data = json.loads(cust_proc.stdout)
        assert cust_data["ok"] is True
        assert cust_data["skill"] == skill_name
        assert cust_data["errors"] == []

    init_sh = (REPO_ROOT / "scripts" / "init_worktree.sh").read_text(encoding="utf-8")
    assert ".agents/bmad-custom" not in init_sh
    assert 'MAIN_ROOT/_bmad/"*' not in init_sh

    gov_py = (REPO_ROOT / "scripts" / "lint_agent_governance.py").read_text(encoding="utf-8")
    assert "bmad-architect-worker" not in gov_py
    assert "docs/agent-playbooks/coder.md" not in gov_py
    assert "check_bmad_v7_customizations" in gov_py
