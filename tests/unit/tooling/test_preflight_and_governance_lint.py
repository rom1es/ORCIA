"""Unit tests for preflight scope sizing gate and governance drift linter."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from scripts.agent_check import main as agent_check_main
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
    (repo / ".agents" / "agents").mkdir(parents=True)
    (repo / ".agents" / "rules").mkdir(parents=True)
    (repo / ".agents" / "bmad-custom").mkdir(parents=True)
    (repo / "docs" / "agent-playbooks" / "layers").mkdir(parents=True)
    (repo / "docs" / "implementation-artifacts").mkdir(parents=True)
    (repo / "scripts" / "agent_check_lib").mkdir(parents=True)

    (repo / "AGENTS.md").write_text(
        "# ORCIA\n\n## On-Demand Playbooks\n"
        "Load: `docs/agent-playbooks/{GOVERNANCE-SSOT,orchestrator,coder,fixer,architect}.md`, "
        "`layers/{backend,frontend}.md`.\n",
        encoding="utf-8",
    )
    (repo / "docs" / "agent-playbooks" / "GOVERNANCE-SSOT.md").write_text(
        "# SSOT\ndiff-cover >= 80%, Tier-1 branch >= 80%, mutmut >= 75%.\n",
        encoding="utf-8",
    )
    (repo / "docs" / "agent-playbooks" / "orchestrator.md").write_text(
        "# Orchestrator\nLoad `docs/agent-playbooks/GOVERNANCE-SSOT.md` and "
        "`docs/agent-playbooks/layers/{backend,frontend}.md`.\n"
        "Route design ambiguity to `bmad-architect-worker`; "
        "escalate code blockers to human operator (never assign code edits to docs-only).\n",
        encoding="utf-8",
    )
    (repo / "docs" / "agent-playbooks" / "coder.md").write_text(
        "# Coder\nLoad `docs/agent-playbooks/layers/{backend,frontend}.md`.\n",
        encoding="utf-8",
    )
    (repo / "docs" / "agent-playbooks" / "fixer.md").write_text(
        "# Fixer\nLoad `docs/agent-playbooks/layers/{backend,frontend}.md`.\n",
        encoding="utf-8",
    )
    (repo / "docs" / "agent-playbooks" / "architect.md").write_text(
        "# Architect\nDocs-only.\n", encoding="utf-8"
    )
    (repo / "docs" / "agent-playbooks" / "layers" / "backend.md").write_text(
        "# Backend\nUse `--fail-under=80`.\n", encoding="utf-8"
    )
    (repo / "docs" / "agent-playbooks" / "layers" / "frontend.md").write_text(
        "# Frontend\n", encoding="utf-8"
    )
    (repo / ".agents" / "rules" / "bmad-model-routing.md").write_text(
        "# Routing\nPlaybooks: `docs/agent-playbooks/{orchestrator,coder,fixer,architect}.md`.\n"
        "Route design ambiguity to `bmad-architect-worker` (`docs-only`); "
        "escalate code/runtime blockers to human operator.\n",
        encoding="utf-8",
    )
    (repo / ".agents" / "agents" / "bmad-architect-worker.md").write_text(
        "---\nname: bmad-architect-worker\nmodel: pro\n"
        "tools: [view_file, grep_search, write_to_file]\n---\nDocs-only.\n",
        encoding="utf-8",
    )
    (repo / ".agents" / "agents" / "bmad-dev-worker.md").write_text(
        "---\nname: bmad-dev-worker\nmodel: flash\npermissionMode: acceptEdits\n"
        "tools: [view_file, write_to_file, run_command]\n---\nFollow `coder.md`.\n",
        encoding="utf-8",
    )
    (repo / ".agents" / "agents" / "bmad-fixer-worker.md").write_text(
        "---\nname: bmad-fixer-worker\nmodel: flash\npermissionMode: acceptEdits\n"
        "tools: [view_file, replace_file_content, run_command]\n---\nFollow `fixer.md`.\n",
        encoding="utf-8",
    )
    (repo / "docs" / "implementation-artifacts" / "TECH-LEAD-REPORT-TEMPLATE.md").write_text(
        "diff-cover >= 80%\n", encoding="utf-8"
    )
    (repo / "scripts" / "scout_pack.py").write_text(
        'RULE = "Tier-1 (branches>=80%, mutmut>=75%)"\n', encoding="utf-8"
    )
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
    impact_json.write_text(
        json.dumps(
            {
                "nodes": [
                    {"file": "apps/api/a.py"},
                    {"path": "apps/api/b.py"},
                    {"file": "packages/core/mod_0.py"},  # duplicate deduped
                ]
            }
        ),
        encoding="utf-8",
    )
    rc_fail = preflight_main(
        [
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
    )
    assert rc_fail == 1
    fail_payload = json.loads(capsys.readouterr().out)
    assert fail_payload["passed"] is False
    assert fail_payload["estimated_files"] == 16

    # --allow-oversize without non-empty --reason still fails closed
    rc_blank = preflight_main(
        [
            "--story",
            str(story),
            "--impact-json",
            str(impact_json),
            "--impact-files",
            "apps/api/c.py",
            "apps/api/d.py",
            "--allow-oversize",
            "--reason",
            "   ",
            "--root",
            str(repo),
        ]
    )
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

    # (b) Unwired / missing playbook & retired verifier.md
    (repo / "AGENTS.md").write_text(
        orig_agents.replace("architect}.md`", "architect,orphan}.md`"), encoding="utf-8"
    )
    assert any("orphan.md" in err for err in lint_agent_governance(repo))
    (repo / "docs" / "agent-playbooks" / "orphan.md").write_text("# Orphan\n", encoding="utf-8")
    assert any("not wired" in err for err in lint_agent_governance(repo))
    (repo / "AGENTS.md").write_text(orig_agents + "Use `verifier.md`.\n", encoding="utf-8")
    assert any("verifier.md" in err for err in lint_agent_governance(repo))
    (repo / "AGENTS.md").write_text(orig_agents, encoding="utf-8")

    # (c) 85% diff-cover contradiction
    (repo / "docs" / "agent-playbooks" / "layers" / "backend.md").write_text(
        "# Backend\ndiff-cover >= 85%, --fail-under=85, branches>=85%\n", encoding="utf-8"
    )
    drift_errs = lint_agent_governance(repo)
    assert any("85%" in err for err in drift_errs)
    (repo / "docs" / "agent-playbooks" / "layers" / "backend.md").write_text(
        "# Backend\nUse `--fail-under=80`.\n", encoding="utf-8"
    )

    # (d) Invalid escalation targeting nonexistent or docs-only agent for code execution
    (repo / ".agents" / "rules" / "bmad-model-routing.md").write_text(
        "# Routing\n`docs/agent-playbooks/{orchestrator,coder,fixer,architect}.md`\n"
        "Escalate code/test failures to `bmad-architect-worker`; "
        "route blockers to `bmad-ghost-worker`.\n",
        encoding="utf-8",
    )
    esc_errs = lint_agent_governance(repo)
    assert any("docs-only agent 'bmad-architect-worker'" in err for err in esc_errs)
    assert any("unknown agent 'bmad-ghost-worker'" in err for err in esc_errs)


@pytest.mark.parametrize(
    ("rel_path", "bad_line"),
    [
        ("AGENTS.md", "- [R-CORE-02] Enforce `--fail-under=85`.\n"),
        (".github/workflows/ci.yml", "      - run: diff-cover coverage.xml --fail-under=85\n"),
        (".agents/threshold.yaml", "fail_under: --fail-under=85\n"),
    ],
)
def test_governance_lint_flags_threshold_drift_in_agents_yml_and_yaml(
    tmp_path: Path, rel_path: str, bad_line: str
) -> None:
    repo = _seed_clean_governance_repo(tmp_path)
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    base = target.read_text(encoding="utf-8") if target.is_file() else ""
    target.write_text(base + bad_line, encoding="utf-8")
    errs = lint_agent_governance(repo)
    assert any(rel_path in err and "85%" in err for err in errs)
