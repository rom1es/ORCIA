"""Unit tests for the ORCIA-internal `bmod-eng-guardrails` BMAD v7.2 adapter and SSOT config."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from scripts.agent_check_lib.budgets import load_budget_config
from scripts.agent_check_lib.coverage_gate import main as coverage_gate_main
from scripts.agent_check_lib.guardrails_config import GuardrailsConfig, load_guardrails_config
from scripts.preflight_story_scope import main as preflight_main

REPO_ROOT = Path(__file__).resolve().parents[3]
MOD_DIR = REPO_ROOT / ".agents" / "skills" / "bmod-eng-guardrails"
VALIDATE_MANIFESTS = REPO_ROOT / ".agents" / "skills" / "bmad" / "scripts" / "validate_manifests.py"
LIST_SKILLS = (
    REPO_ROOT / ".agents" / "skills" / "bmad-customize" / "scripts" / "list_customizable_skills.py"
)
RESOLVE_CUSTOMIZATION = REPO_ROOT / "_bmad" / "scripts" / "resolve_customization.py"
CLI_SCRIPT = MOD_DIR / "scripts" / "eng_guardrails_cli.py"


def _extract_frontmatter_description(skill_md: Path) -> str:
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    assert lines[0].strip() == "---"
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("description:"):
            return line.split(":", 1)[1].strip()
    raise AssertionError("Missing description in SKILL.md frontmatter")


def test_bmod_eng_guardrails_manifest_and_c0_budget(tmp_path: Path) -> None:
    skill_md = MOD_DIR / "SKILL.md"
    assert skill_md.is_file()
    assert len(skill_md.read_bytes()) <= 400
    desc = _extract_frontmatter_description(skill_md)
    assert 0 < len(desc.encode("utf-8")) <= 100

    staged = tmp_path / "skills" / "bmod-eng-guardrails"
    shutil.copytree(MOD_DIR, staged)
    proc = subprocess.run(
        [sys.executable, str(VALIDATE_MANIFESTS), "--project-root", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "bmod files valid:" in proc.stdout
    assert "1 module records" in proc.stdout


def test_guardrails_config_defaults_and_layer_precedence(tmp_path: Path) -> None:
    default_cfg = load_guardrails_config(tmp_path)
    assert default_cfg == GuardrailsConfig()
    assert default_cfg.diff_cover_min == 80
    assert default_cfg.tier1_branch_min == 80.0
    assert default_cfg.max_story_files == 15
    assert default_cfg.max_unit_test_s == 1.0
    assert "auth_iam" in default_cfg.tier1_domain_specs

    (tmp_path / "_bmad" / "custom").mkdir(parents=True)
    (tmp_path / "_bmad" / "config.toml").write_text(
        "[modules.eng-guardrails]\n"
        'stack = "ts-react"\n'
        'diff_cover_min = "75"\n'
        'max_story_files = "12"\n',
        encoding="utf-8",
    )
    (tmp_path / "_bmad" / "custom" / "config.toml").write_text(
        '[modules.eng-guardrails]\ndiff_cover_min = 82\nunit_test_budget_s = "0.5"\n',
        encoding="utf-8",
    )
    (tmp_path / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        'stack = "java-quarkus"\n'
        "max_story_files = 9\n"
        "tier1_branch_min = 75.0\n"
        'diff_excludes = ["target/**"]\n'
        'barrel_hub_modules = ["com.example.App"]\n\n'
        "[tier1_domain_specs]\n"
        'payments = ["src/main/java/payments/"]\n',
        encoding="utf-8",
    )

    cfg = load_guardrails_config(tmp_path)
    assert cfg.stack == "java-quarkus"
    assert cfg.diff_cover_min == 82
    assert cfg.tier1_branch_min == 75.0
    assert cfg.max_story_files == 9
    assert cfg.max_unit_test_s == 0.5
    assert cfg.diff_excludes == ("target/**",)
    assert cfg.barrel_hub_modules == frozenset({"com.example.App"})
    assert cfg.tier1_domain_specs == {"payments": ("src/main/java/payments/",)}

    explicit = tmp_path / "override.toml"
    explicit.write_text('stack = "go"\nmax_story_files = 4\n', encoding="utf-8")
    explicit_cfg = load_guardrails_config(tmp_path, config_path=explicit)
    assert explicit_cfg.stack == "go"
    assert explicit_cfg.max_story_files == 4


def test_guardrails_config_wired_into_preflight_budget_and_coverage_gate(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ORCIA_BUDGET_MAX_UNIT_TEST_S", raising=False)
    (tmp_path / "_bmad" / "custom").mkdir(parents=True)
    (tmp_path / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        "max_story_files = 3\n"
        "max_unit_test_s = 0.4\n"
        "tier1_branch_min = 70.0\n\n"
        "[tier1_domain_specs]\n"
        'payments = ["payments/ledger.py"]\n',
        encoding="utf-8",
    )

    files = [f"src/mod_{i}.py" for i in range(4)]
    for rel in files:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("x = 1\n", encoding="utf-8")
    story = tmp_path / "story.md"
    story.write_text("\n".join(f"- `{p}`" for p in files) + "\n", encoding="utf-8")

    rc_preflight = preflight_main(["--root", str(tmp_path), "--story", str(story)])
    assert rc_preflight == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is False
    assert "Scope 4 > 3" in payload["reason"]

    budget_cfg = load_budget_config(tmp_path)
    assert budget_cfg.max_unit_test_s == 0.4

    xml_path = tmp_path / "cov.xml"
    xml_path.write_text(
        '<?xml version="1.0" ?>\n'
        '<coverage branch-rate="0.65" line-rate="0.65">\n'
        '  <packages><package name="payments"><classes>\n'
        '    <class name="ledger" filename="payments/ledger.py" '
        'line-rate="0.65" branch-rate="0.65"><lines/></class>\n'
        "  </classes></package></packages>\n"
        "</coverage>\n",
        encoding="utf-8",
    )
    rc_cov = coverage_gate_main(
        [
            "--xml",
            str(xml_path),
            "--mode",
            "enforce",
            "--enforce-domain",
            "payments",
            "--repo-root",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out
    assert rc_cov == 1
    assert "FAIL" in out
    assert "payments/ledger.py" in out
    assert "70.0%" in out


def test_eng_guardrails_cli_lists_all_subcommands(capsys: pytest.CaptureFixture[str]) -> None:
    spec = importlib.util.spec_from_file_location("eng_guardrails_cli_test", CLI_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    rc = mod.main(["--list"])
    assert rc == 0
    out = capsys.readouterr().out
    expected = {
        "preflight",
        "scout",
        "gate",
        "lint-tests",
        "lint-rules",
        "lint-governance",
        "lint-spine",
        "budget",
        "stage-diff",
        "token-report",
        "generate-tlr",
    }
    listed = {line.split(":", 1)[0].strip() for line in out.splitlines() if ":" in line}
    assert listed == expected


def test_coverage_gate_touched_only_and_gate_runner_scope(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from scripts.agent_check_lib.env import ToolchainEnv
    from scripts.agent_check_lib.gate_runner import build_gate_plan

    xml_path = tmp_path / "cov.xml"
    xml_path.write_text(
        "<coverage><packages><package><classes>\n"
        '  <class filename="orcia_api/routers/auth.py" line-rate="0.65" branch-rate="0.65"/>\n'
        "</classes></package></packages></coverage>\n",
        encoding="utf-8",
    )
    # 1. Global mode (CI) still fails on auth.py < 80%.
    assert (
        coverage_gate_main(
            ["--xml", str(xml_path), "--mode", "enforce", "--enforce-domain", "auth_iam"]
        )
        == 1
    )
    capsys.readouterr()

    # 2. Scoped --touched-files skips untouched auth.py and passes.
    rc_untouched = coverage_gate_main(
        [
            "--xml",
            str(xml_path),
            "--mode",
            "enforce",
            "--enforce-domain",
            "auth_iam",
            "--touched-files",
            "apps/api/src/orcia_api/routers/human_gates.py",
        ]
    )
    out_untouched = capsys.readouterr().out
    assert rc_untouched == 0
    assert "scope=touched-only, touched_tier1=0" in out_untouched

    # 3. Scoped --touched-files enforces touched auth.py and fails.
    assert (
        coverage_gate_main(
            [
                "--xml",
                str(xml_path),
                "--mode",
                "enforce",
                "--enforce-domain",
                "auth_iam",
                "--touched-files",
                "apps/api/src/orcia_api/routers/auth.py",
            ]
        )
        == 1
    )
    capsys.readouterr()

    # 4. gate_runner pre-merge passes --touched-files on non-git repo.
    repo = tmp_path / "repo"
    (repo / ".venv" / "bin").mkdir(parents=True)
    for b in ("ruff", "mypy", "lint-imports"):
        (repo / ".venv" / "bin" / b).write_text("#!/bin/sh\n", encoding="utf-8")
    (repo / "scripts" / "agent_check_lib").mkdir(parents=True)
    (repo / "scripts" / "agent_check_lib" / "coverage_gate.py").write_text("#\n", encoding="utf-8")
    (repo / "apps" / "api" / "src").mkdir(parents=True)
    (repo / "apps" / "api" / "src" / "x.py").write_text("x=1\n", encoding="utf-8")
    env_info = ToolchainEnv(
        repo_root=repo,
        venv_dir=repo / ".venv",
        python_bin=Path("python"),
        ruff_bin=repo / ".venv" / "bin" / "ruff",
        mypy_bin=repo / ".venv" / "bin" / "mypy",
        lint_imports_bin=repo / ".venv" / "bin" / "lint-imports",
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(repo),
    )
    plan = build_gate_plan(
        env_info,
        profile="pre-merge",
        touched_files=["apps/api/src/x.py"],
        coverage_xml_path=xml_path,
    )
    cov_spec = next(s for s in plan if s.name == "coverage-gate")
    assert "--touched-files" in cov_spec.command
    assert "apps/api/src/x.py" in cov_spec.command


def test_bmod_eng_guardrails_customize_toml_and_orcia_adapter_contract(tmp_path: Path) -> None:
    customize_toml = MOD_DIR / "customize.toml"
    assert customize_toml.is_file()
    parsed = tomllib.loads(customize_toml.read_text(encoding="utf-8"))
    assert "workflow" in parsed

    readme = (MOD_DIR / "README.md").read_text(encoding="utf-8")
    assert "ORCIA-internal" in readme

    list_proc = subprocess.run(
        [
            sys.executable,
            str(LIST_SKILLS),
            "--project-root",
            str(REPO_ROOT),
            "--skills-root",
            str(REPO_ROOT / ".agents" / "skills"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert list_proc.returncode == 0, list_proc.stderr
    payload = json.loads(list_proc.stdout)
    assert payload["errors"] == []
    assert any(w["name"] == "bmod-eng-guardrails" for w in payload["workflows"])

    cust_proc = subprocess.run(
        [
            sys.executable,
            str(RESOLVE_CUSTOMIZATION),
            "--project-root",
            str(REPO_ROOT),
            "--no-workspace",
            "--skill",
            str(MOD_DIR),
            "--check",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert cust_proc.returncode == 0, cust_proc.stderr
    assert json.loads(cust_proc.stdout)["ok"] is True

    spec = importlib.util.spec_from_file_location("eng_guardrails_cli_adapter", CLI_SCRIPT)
    assert spec is not None and spec.loader is not None
    cli_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli_mod)

    outside_proc = subprocess.run(
        [sys.executable, str(CLI_SCRIPT), "--repo-root", str(tmp_path), "gate"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert outside_proc.returncode == 2
    assert "ORCIA repo root" in outside_proc.stderr

    cmd, _ = cli_mod.build_target_command(
        "gate", ["--profile", "pre-merge", "--base-rev", "abc1234"], repo_root=REPO_ROOT
    )
    assert "--base-rev" in cmd and "abc1234" in cmd
    sd_cmd, _ = cli_mod.build_target_command("stage-diff", ["--base", "HEAD"], repo_root=REPO_ROOT)
    assert sd_cmd[-3:] == ["stage-diff", "--base", "HEAD"]


def test_unit_test_budget_key_alias_precedence_no_silent_masking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ORCIA_BUDGET_MAX_UNIT_TEST_S", raising=False)
    (tmp_path / "_bmad" / "custom").mkdir(parents=True)
    (tmp_path / "scripts").mkdir(parents=True)
    (tmp_path / "scripts" / "test_budgets.json").write_text(
        json.dumps({"max_unit_test_duration_s": 1.0}), encoding="utf-8"
    )

    # Fallback to test_budgets.json when no guardrails layer configures unit_test_budget_s
    (tmp_path / "_bmad" / "config.toml").write_text(
        '[modules.eng-guardrails]\nstack = "python-ts"\n', encoding="utf-8"
    )
    assert load_budget_config(tmp_path).max_unit_test_s == 1.0

    # Higher layer unit_test_budget_s overrides lower layer legacy max_unit_test_s
    (tmp_path / "_bmad" / "config.toml").write_text(
        "[modules.eng-guardrails]\nmax_unit_test_s = 1.0\n", encoding="utf-8"
    )
    (tmp_path / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        "unit_test_budget_s = 0.4\n", encoding="utf-8"
    )
    assert load_guardrails_config(tmp_path).max_unit_test_s == 0.4
    assert load_guardrails_config(tmp_path).unit_test_budget_s == 0.4
    assert load_budget_config(tmp_path).max_unit_test_s == 0.4

    # Higher layer legacy max_unit_test_s overrides lower layer unit_test_budget_s
    (tmp_path / "_bmad" / "config.toml").write_text(
        '[modules.eng-guardrails]\nunit_test_budget_s = "1.0"\n', encoding="utf-8"
    )
    (tmp_path / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        "max_unit_test_s = 0.3\n", encoding="utf-8"
    )
    assert load_guardrails_config(tmp_path).max_unit_test_s == 0.3
    assert load_budget_config(tmp_path).max_unit_test_s == 0.3


def test_eng_guardrails_cli_mirrors_are_byte_identical() -> None:
    mirror = REPO_ROOT / "_bmad" / "eng-guardrails" / "scripts" / "eng_guardrails_cli.py"
    assert CLI_SCRIPT.is_file()
    assert mirror.is_file()
    assert CLI_SCRIPT.read_bytes() == mirror.read_bytes()
