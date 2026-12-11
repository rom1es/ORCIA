"""Unit tests for preflight scope sizing gate and governance drift linter."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from scripts.agent_check import main as agent_check_main
from scripts.agent_check_lib.guardrails_config import is_diff_excluded
from scripts.check_agent_rules import MAX_ALWAYS_ON_TOTAL_BYTES, lint_agent_rules
from scripts.check_agent_rules import main as rules_main
from scripts.lint_agent_governance import MAX_AGENTS_BYTES, lint_agent_governance
from scripts.lint_agent_governance import main as gov_main
from scripts.preflight_story_scope import main as preflight_main

REPO_ROOT = Path(__file__).resolve().parents[3]


def _make_files(root: Path, rels: list[str]) -> None:
    for rel in rels:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("// ok\n", encoding="utf-8")


def _seed_clean_governance_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "gov_repo"
    for d in (
        repo / ".agents" / "skills",
        repo / "_bmad" / "custom",
        repo / "docs" / "agent-playbooks" / "layers",
        repo / "docs" / "implementation-artifacts",
        repo / "scripts" / "agent_check_lib",
    ):
        d.mkdir(parents=True)
    seed_files = {
        "AGENTS.md": "# ORCIA\n\n- [R-CORE-02] diff-cover >= 80%\n",
        "docs/agent-playbooks/GOVERNANCE-SSOT.md": (
            "# SSOT\ndiff-cover >= 80%, Tier-1 branch >= 80%, mutmut >= 75%.\n"
            "Overrides live in `_bmad/custom/*.toml`.\n"
        ),
        "docs/agent-playbooks/layers/backend.md": "# Backend\nUse `--fail-under=80`.\n",
        "docs/agent-playbooks/layers/frontend.md": "# Frontend\n",
        "docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md": "diff-cover >= 80%\n",
        "scripts/scout_pack.py": 'RULE = "Tier-1 (branches>=80%, mutmut>=75%)"\n',
    }
    for rel, txt in seed_files.items():
        (repo / rel).write_text(txt, encoding="utf-8")
    return repo


def test_preflight_rejects_missing_brace_paths_and_tolerates_new_and_globs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    _make_files(
        repo,
        [
            "packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx",
            "apps/web/src/features/inbox/index.tsx",
        ],
    )
    story = repo / "story.md"
    story.write_text(
        "**Impacted Files:** `apps/web/src/features/inbox/index.tsx`, "
        "`packages/ui/src/primitives/{AssistantFoldersAndCollaborativeThreadView,"
        "AssistantUserQuestionBubble}.tsx`, `apps/web/src/i18n/locales/*assistant*.ts`.\n"
        "- Create `scripts/brand_new_tool.py` (new)\n"
        "- `scripts/to_create_helper.py` (to create)\n",
        encoding="utf-8",
    )
    rc = preflight_main(["--story", str(story), "--root", str(repo)])
    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is False
    assert payload["missing_paths"] == [
        "packages/ui/src/primitives/AssistantUserQuestionBubble.tsx"
    ]
    assert payload["estimated_files"] == 6

    # Fix missing brace target; new/create paths and globs pass cleanly
    _make_files(repo, ["packages/ui/src/primitives/AssistantUserQuestionBubble.tsx"])
    rc_ok = agent_check_main(["preflight", "--story", str(story), "--root", str(repo)])
    assert rc_ok == 0
    ok_payload = json.loads(capsys.readouterr().out)
    assert ok_payload["passed"] is True
    assert ok_payload["missing_paths"] == []
    assert ok_payload["estimated_files"] == 6


def test_preflight_scope_ceiling_override_and_impact_json_merge(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    existing = [f"packages/core/mod_{i}.py" for i in range(12)]
    _make_files(repo, existing)
    story = repo / "story.md"
    story.write_text("\n".join(f"- `{p}`" for p in existing) + "\n", encoding="utf-8")

    # 12 spec files + 4 from --impact-json dict (nodes/files) = 16 > 15
    impact_json = repo / "impact.json"
    nodes = [
        {"file": "apps/api/a.py"},
        {"path": "apps/api/b.py"},
        {"file": "packages/core/mod_0.py"},
    ]
    impact_json.write_text(json.dumps({"nodes": nodes}), encoding="utf-8")
    imp_args = [
        "--story",
        str(story),
        "--impact-json",
        str(impact_json),
        "--impact-files",
        "apps/api/c.py",
        "apps/api/d.py",
        "--root",
        str(repo),
    ]
    rc_fail = preflight_main(imp_args)
    assert rc_fail == 1
    fail_payload = json.loads(capsys.readouterr().out)
    assert fail_payload["passed"] is False
    assert fail_payload["estimated_files"] == 16

    # --allow-oversize without non-empty --reason still fails closed
    rc_blank = preflight_main([*imp_args, "--allow-oversize", "--reason", "   "])
    assert rc_blank == 1
    assert json.loads(capsys.readouterr().out)["passed"] is False

    # --allow-oversize with non-empty --reason passes, and list-style impact JSON merges cleanly
    impact_list = repo / "impact_list.json"
    impact_list.write_text(
        json.dumps(["apps/api/a.py", "apps/api/b.py", "apps/api/c.py", "apps/api/d.py"]),
        encoding="utf-8",
    )
    rc_override = preflight_main(
        [
            "--story",
            str(story),
            "--impact-json",
            str(impact_list),
            "--allow-oversize",
            "--reason",
            "Split into Wave 1 and Wave 2",
            "--root",
            str(repo),
        ]
    )
    assert rc_override == 0
    pass_payload = json.loads(capsys.readouterr().out)
    assert pass_payload["passed"] is True
    assert pass_payload["estimated_files"] == 16
    assert "Wave 1" in pass_payload["reason"]


def test_governance_lint_passes_real_repo_and_flags_drift_fixtures(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert lint_agent_governance(REPO_ROOT) == []
    assert gov_main(["--root", str(REPO_ROOT)]) == 0
    assert "PASS [governance-lint]" in capsys.readouterr().out

    repo = _seed_clean_governance_repo(tmp_path)
    assert lint_agent_governance(repo) == []

    # (a) AGENTS.md > 4096 B
    orig_agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
    (repo / "AGENTS.md").write_text(orig_agents + ("x" * MAX_AGENTS_BYTES), encoding="utf-8")
    assert any("4096 B" in err for err in lint_agent_governance(repo))
    assert gov_main(["--root", str(repo)]) == 1
    assert "FAIL [governance-lint]" in capsys.readouterr().out

    # (b) Retired v6 artifact references
    for token in (
        "verifier.md",
        "orchestrator.md",
        ".agents/bmad-custom",
        "[[workflow.review_layers]]",
    ):
        (repo / "AGENTS.md").write_text(orig_agents + f"Ref `{token}`.\n", encoding="utf-8")
        assert any(token in err for err in lint_agent_governance(repo))
    (repo / "AGENTS.md").write_text(orig_agents, encoding="utf-8")

    # (c) 85% diff-cover contradiction
    (repo / "docs" / "agent-playbooks" / "layers" / "backend.md").write_text(
        "# Backend\ndiff-cover >= 85%, --fail-under=85, branches>=85%\n", encoding="utf-8"
    )
    drift_errs = lint_agent_governance(repo)
    assert len(drift_errs) == 4
    assert any("85%" in err and "backend.md" in err for err in drift_errs)
    (repo / "docs" / "agent-playbooks" / "layers" / "backend.md").write_text(
        "# Backend\nUse `--fail-under=80`.\n", encoding="utf-8"
    )


def test_governance_lint_validates_bmad_v7_custom_tomls(tmp_path: Path) -> None:
    repo = _seed_clean_governance_repo(tmp_path)
    (repo / "_bmad" / "scripts").symlink_to(REPO_ROOT / "_bmad" / "scripts")
    (repo / "_bmad" / "config.toml").write_text(
        '[core]\nproject_name = "ORCIA"\n', encoding="utf-8"
    )
    (repo / ".agents" / "skills" / "bmad-build").symlink_to(
        REPO_ROOT / ".agents" / "skills" / "bmad-build"
    )

    # Valid team overrides + ignored *.user.toml pass cleanly
    (repo / "_bmad" / "custom" / "config.toml").write_text(
        '[core]\nproject_name = "ORCIA"\n', encoding="utf-8"
    )
    (repo / "_bmad" / "custom" / "bmad-build.toml").write_text(
        '[workflow]\nroute = "full"\n', encoding="utf-8"
    )
    (repo / "_bmad" / "custom" / "unmatched-skill.user.toml").write_text(
        "[workflow]\nroute = 'full'\n", encoding="utf-8"
    )
    assert lint_agent_governance(repo) == []

    # Invalid TOML syntax or unknown customization key fails closed
    (repo / "_bmad" / "custom" / "bmad-build.toml").write_text(
        "[workflow]\nnonexistent_v7_key = 1\n", encoding="utf-8"
    )
    errs = lint_agent_governance(repo)
    assert any("bmad-build" in err and "nonexistent_v7_key" in err for err in errs)

    (repo / "_bmad" / "custom" / "bmad-build.toml").write_text(
        "[workflow\nbroken", encoding="utf-8"
    )
    assert any("invalid TOML syntax" in err for err in lint_agent_governance(repo))
    assert gov_main(["--root", str(repo)]) == 1


@pytest.mark.parametrize(
    ("rel_path", "bad_line"),
    [
        ("AGENTS.md", "- [R-CORE-02] Enforce `--fail-under=85`.\n"),
        (".github/workflows/ci.yml", "      - run: diff-cover coverage.xml --fail-under=85\n"),
        ("_bmad/custom/rules.toml", '[[rule]]\nprepend = "diff-cover >= 85%"\n'),
    ],
)
def test_governance_lint_flags_threshold_drift_in_agents_yml_and_custom_toml(
    tmp_path: Path, rel_path: str, bad_line: str
) -> None:
    repo = _seed_clean_governance_repo(tmp_path)
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    base = target.read_text(encoding="utf-8") if target.is_file() else ""
    target.write_text(base + bad_line, encoding="utf-8")
    errs = lint_agent_governance(repo)
    assert any(rel_path in err and "85%" in err for err in errs)


@pytest.mark.story("ORC-02")
def test_governance_ssot_and_agents_diff_read_carveout_within_budgets(
    capsys: pytest.CaptureFixture[str],
) -> None:
    agents_path = REPO_ROOT / "AGENTS.md"
    assert len(agents_path.read_bytes()) <= MAX_AGENTS_BYTES
    agents_text = agents_path.read_text(encoding="utf-8")
    r_read_01 = next(line for line in agents_text.splitlines() if "[R-READ-01]" in line)
    assert ".agent_check/tmp/*.diff" in r_read_01
    assert "400-600" in r_read_01

    assert lint_agent_rules(REPO_ROOT) == []
    assert rules_main(["--root", str(REPO_ROOT)]) == 0
    rules_out = capsys.readouterr().out
    assert f"<= {MAX_ALWAYS_ON_TOTAL_BYTES} B" in rules_out

    ssot = (REPO_ROOT / "docs" / "agent-playbooks" / "GOVERNANCE-SSOT.md").read_text(
        encoding="utf-8"
    )
    _, sec3_to_5 = ssot.split("## 3.", maxsplit=1)
    sec3, sec4_and_5 = sec3_to_5.split("## 4.", maxsplit=1)
    sec4, sec5 = sec4_and_5.split("## 5.", maxsplit=1)
    for tok in (
        "1-line `post-worker` `.agent_check/gate_verdict.json` verdict",
        "## Code Map",
        "agent_check.py static",
        "pytest",
        "ruff",
        "mypy",
        "edge-case-hunter",
        "raw JSON",
    ):
        assert tok in sec3
    assert "Never re-engage `bmad-dev-worker`" in sec4
    assert "stateless `bmad-fixer-worker`" in sec4
    assert "W_plan > 3k" in sec5
    assert "Approve and stop" in sec5


def test_preflight_filters_diff_excluded_archive_paths_with_segment_boundary(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    excludes = (
        "docs/implementation-artifacts/archive-v6/**",
        "docs/implementation-artifacts/bmad/archive/**",
        "packages/*/dist/*",
    )
    assert is_diff_excluded("./docs\\implementation-artifacts\\archive-v6\\old.md", excludes)
    assert is_diff_excluded("docs/implementation-artifacts/bmad/archive/ep.md", excludes)
    assert is_diff_excluded("packages/ui/dist/bundle.js", excludes)
    assert not is_diff_excluded("docs/implementation-artifacts/archive-v60/doc.md", excludes)
    assert not is_diff_excluded(".", excludes)
    assert is_diff_excluded("docs/sub/readme.md", ("docs/*/**",))
    assert not is_diff_excluded("docs/readme.md", ("docs/*/**",))

    repo = tmp_path / "repo"
    (repo / "_bmad" / "custom").mkdir(parents=True)
    (repo / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        (REPO_ROOT / "_bmad" / "custom" / "eng-guardrails.toml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    _make_files(
        repo, ["scripts/active_tool.py", "docs/implementation-artifacts/archive-v60/doc.md"]
    )
    story = repo / "story.md"
    story.write_text(
        "- `scripts/active_tool.py`\n"
        "- `docs/implementation-artifacts/archive-v6/missing_v6.md`\n"
        "- `docs/implementation-artifacts/bmad/archive/missing_ep.md`\n"
        "- `docs/implementation-artifacts/archive-v60/doc.md`\n",
        encoding="utf-8",
    )
    impact = repo / "impact.json"
    impact_paths = [
        "docs/implementation-artifacts/archive-v6/imp.md",
        "docs/implementation-artifacts/bmad/archive/imp2.md",
        "scripts/active_tool.py",
    ]
    impact.write_text(json.dumps(impact_paths), encoding="utf-8")
    rc = preflight_main(
        [
            "--story",
            str(story),
            "--impact-json",
            str(impact),
            "--impact-files",
            "docs/implementation-artifacts/archive-v6/cli.md",
            "--root",
            str(repo),
        ]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload == {
        "passed": True,
        "estimated_files": 2,
        "missing_paths": [],
        "reason": "OK (2 <= 15 files)",
    }

    story.write_text(
        story.read_text(encoding="utf-8")
        + "- `docs/implementation-artifacts/archive-v60/miss.md`\n",
        encoding="utf-8",
    )
    assert preflight_main(["--story", str(story), "--root", str(repo)]) == 1
    miss_payload = json.loads(capsys.readouterr().out)
    assert miss_payload["missing_paths"] == ["docs/implementation-artifacts/archive-v60/miss.md"]


def test_preflight_warns_above_1600_estimated_tokens_and_stays_clean_below(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    _make_files(repo, ["scripts/active_tool.py"])
    small = repo / "small-plan.md"
    small.write_text("- `scripts/active_tool.py`\n", encoding="utf-8")
    assert preflight_main(["--story", str(small), "--root", str(repo)]) == 0
    small_cap = capsys.readouterr()
    assert set(json.loads(small_cap.out)) == {
        "passed",
        "estimated_files",
        "missing_paths",
        "reason",
    }
    assert small_cap.err == ""

    large = repo / "large-plan.md"
    large.write_text("- `scripts/active_tool.py`\n" + ("word " * 1300), encoding="utf-8")
    assert preflight_main(["--story", str(large), "--root", str(repo)]) == 0
    large_cap = capsys.readouterr()
    payload = json.loads(large_cap.out)
    assert payload["passed"] is True
    assert payload["estimated_tokens"] > 1600
    assert any("1,300" in w for w in payload["warnings"])
    assert "1,300" in large_cap.err
