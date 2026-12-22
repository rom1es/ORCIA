"""Hermetic unit tests for pre-commit and post-commit TLR git lineage collection."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from scripts.tlr_generator_lib.lineage import collect_git_lineage

from scripts import generate_story_tlr

_AD17_TABLE = (
    "### AD-17 Test Delta\n"
    "| AD-17 Layer | Status (`Extend | Create | Consolidate/Delete | N/A`) "
    "| Target File(s) / Matrix | Locked Invariant / `N/A` Justification |\n"
    "| :--- | :--- | :--- | :--- |\n"
    "| **L1a — Python Unit** | Create | `tests/unit/test_new_feature.py` | New feature |\n"
    "| **L1b — TS / Vitest** | N/A | — | N/A: backend-only change |\n"
    "| **L2 — PG18 / Redis / S3** | N/A | — | N/A: pure unit logic |\n"
    "| **L3 — Contract & Conformance** | N/A | — | N/A: no OpenAPI change |\n"
    "| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no LLM eval change |\n"
    "| **Security / Red-Team** | N/A | — | N/A: no auth boundary change |\n"
    "| **L5 — Playwright E2E** | N/A | — | N/A: not required by story ACs |\n"
)


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True
    )
    return proc.stdout.strip()


def _seed_base_repo(tmp_path: Path) -> tuple[Path, str, Path, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "tlr@orcia.local")
    _git(repo, "config", "user.name", "TLR Test")
    (repo / ".gitignore").write_text(".agent_check/\n*.ignored\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text("# ORCIA\n", encoding="utf-8")
    (repo / "packages" / "orcia-core").mkdir(parents=True)
    (repo / "packages" / "orcia-core" / "auth.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "tests" / "unit").mkdir(parents=True)
    (repo / "tests" / "unit" / "test_auth.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8"
    )
    plan_path = (
        repo / "docs" / "implementation-artifacts" / "bmad" / "backlog" / "story-9-lineage-plan.md"
    )
    plan_path.parent.mkdir(parents=True)
    plan_path.write_text("placeholder\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "baseline")
    base_rev = _git(repo, "rev-parse", "HEAD")

    # Keep plan file tracked at baseline so dirty-tree assertions focus strictly on story edits.
    plan_path.write_text(
        f"---\ntitle: 'Lineage Fix'\ntype: bugfix\nticket: 'story-9-lineage'\n"
        f"created: '2026-12-22'\nstatus: built\nbaseline_revision: '{base_rev}'\n"
        f"route: full\nrisk: medium\n---\n\n"
        "## Intent\nFix pre-commit TLR diff.\n\n"
        "## Tasks & Acceptance\n- [x] `packages/orcia-core/auth.py` -- update -- fix\n\n"
        f"## Verification\n\n{_AD17_TABLE}\n",
        encoding="utf-8",
    )
    _git(repo, "add", str(plan_path))
    _git(repo, "commit", "-q", "-m", "chore: record baseline plan")
    base_rev = _git(repo, "rev-parse", "HEAD")

    ac_dir = repo / ".agent_check"
    ac_dir.mkdir(parents=True)
    verdict = {
        "schema_version": 1,
        "profile": "pre-merge",
        "passed": True,
        "worker_claim_passed": True,
        "worker_claim_contradicted": False,
        "checks": [
            {
                "name": "ruff-check",
                "command": ["ruff", "check", "."],
                "exit_code": 0,
                "passed": True,
                "duration_s": 0.1,
                "excerpt": "",
            }
        ],
    }
    (ac_dir / "gate_verdict.json").write_text(json.dumps(verdict), encoding="utf-8")
    (ac_dir / "token_report.json").write_text(
        json.dumps({"conversations_matched": 0, "matched_conv_ids": []}), encoding="utf-8"
    )
    out_file = (
        repo
        / "docs"
        / "implementation-artifacts"
        / "tech-lead-reports"
        / "2026-12-22-story-9-lineage-tech-lead-report.md"
    )
    return repo, base_rev, plan_path, out_file


def _apply_story_changes(repo: Path) -> None:
    (repo / "packages" / "orcia-core" / "auth.py").write_text("x = 2\ny = 3\n", encoding="utf-8")
    (repo / "packages" / "orcia-core" / "staged.py").write_text("s = 1\ns2 = 2\n", encoding="utf-8")
    _git(repo, "add", "packages/orcia-core/staged.py")
    (repo / "packages" / "orcia-core" / "untracked.py").write_text("u = 1\n", encoding="utf-8")
    (repo / "tests" / "unit" / "test_new_feature.py").write_text(
        "def test_new():\n    assert 1 == 1\n", encoding="utf-8"
    )
    (repo / "temp.ignored").write_text("ignore me\n", encoding="utf-8")


def test_pre_commit_dirty_tree_includes_worktree_and_untracked_excluding_tlr(
    tmp_path: Path,
) -> None:
    repo, base_rev, plan_path, out_file = _seed_base_repo(tmp_path)
    _apply_story_changes(repo)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("# stale tlr\n", encoding="utf-8")

    rc = generate_story_tlr.main(
        [
            "--repo-root",
            str(repo),
            "--plan",
            str(plan_path),
            "--base-rev",
            base_rev,
            "--date",
            "2026-12-22",
            "--out",
            str(out_file),
            "--sync-index",
        ]
    )
    assert rc == 0

    rendered = out_file.read_text(encoding="utf-8")
    assert "No committed diff from baseline" not in rendered
    assert "| `packages/orcia-core/auth.py` | Modified | `+2 / -1` |" in rendered
    assert "| `packages/orcia-core/staged.py` | Created | `+2 / -0` |" in rendered
    assert "| `packages/orcia-core/untracked.py` | Created | `+1 / -0` |" in rendered
    assert "| `tests/unit/test_new_feature.py` | Created | `+2 / -0` |" in rendered
    assert "temp.ignored" not in rendered
    assert out_file.name not in rendered
    assert "tech-lead-reports/README.md" not in rendered
    assert "- **Test File Delta**: `+1` added test files | `-0` removed test files" in rendered
    assert "tests/unit/test_new_feature.py" in rendered.split("### 3.3")[1].split("### 3.4")[0]

    # Idempotent check when generated TLR and README.md are untracked on disk.
    rc_check = generate_story_tlr.main(
        [
            "--repo-root",
            str(repo),
            "--plan",
            str(plan_path),
            "--base-rev",
            base_rev,
            "--date",
            "2026-12-22",
            "--out",
            str(out_file),
            "--check",
        ]
    )
    assert rc_check == 0


def test_post_commit_clean_tree_uses_commit_range(tmp_path: Path) -> None:
    repo, base_rev, plan_path, out_file = _seed_base_repo(tmp_path)
    _apply_story_changes(repo)
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "feat: story 9 lineage")
    commit_sha = _git(repo, "rev-parse", "--short", "HEAD")

    # Ignored file remains on disk; must NOT trigger dirty-tree mode.
    assert (repo / "temp.ignored").is_file()

    lineage = collect_git_lineage(repo, base_rev, allow_partial=False)
    assert lineage.commits == (commit_sha,)
    assert lineage.test_files_added == 1
    assert lineage.test_files_removed == 0
    assert {fc.path for fc in lineage.files} == {
        "packages/orcia-core/auth.py",
        "packages/orcia-core/staged.py",
        "packages/orcia-core/untracked.py",
        "tests/unit/test_new_feature.py",
    }

    rc = generate_story_tlr.main(
        [
            "--repo-root",
            str(repo),
            "--plan",
            str(plan_path),
            "--base-rev",
            base_rev,
            "--date",
            "2026-12-22",
            "--out",
            str(out_file),
            "--sync-index",
        ]
    )
    assert rc == 0
    rendered = out_file.read_text(encoding="utf-8")
    assert f"`{commit_sha}`" in rendered
    assert "`uncommitted / local`" not in rendered
    assert "- **Test File Delta**: `+1` added test files | `-0` removed test files" in rendered

    rc_check = generate_story_tlr.main(
        [
            "--repo-root",
            str(repo),
            "--plan",
            str(plan_path),
            "--base-rev",
            base_rev,
            "--date",
            "2026-12-22",
            "--out",
            str(out_file),
            "--check",
        ]
    )
    assert rc_check == 0


def test_clean_tree_at_baseline_reports_empty_diff(tmp_path: Path) -> None:
    repo, base_rev, plan_path, out_file = _seed_base_repo(tmp_path)
    lineage = collect_git_lineage(repo, base_rev, allow_partial=False)
    assert lineage.commits == ()
    assert lineage.files == ()
    assert lineage.test_files_added == 0
    assert lineage.test_files_removed == 0

    rc = generate_story_tlr.main(
        [
            "--repo-root",
            str(repo),
            "--plan",
            str(plan_path),
            "--base-rev",
            base_rev,
            "--date",
            "2026-12-22",
            "--out",
            str(out_file),
        ]
    )
    assert rc == 0
    rendered = out_file.read_text(encoding="utf-8")
    assert "No committed diff from baseline" in rendered
    assert "- **Test File Delta**: `+0` added test files | `-0` removed test files" in rendered


def test_mixed_committed_and_dirty_plus_explicit_head_rev(tmp_path: Path) -> None:
    repo, base_rev, _, _ = _seed_base_repo(tmp_path)
    (repo / "packages" / "orcia-core" / "committed.py").write_text("c = 1\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "feat: part 1")
    part1_rev = _git(repo, "rev-parse", "HEAD")

    # Add uncommitted working-tree changes including a new test file.
    (repo / "packages" / "orcia-core" / "wip.py").write_text("w = 1\nw2 = 2\n", encoding="utf-8")
    (repo / "tests" / "unit" / "test_wip.py").write_text(
        "def test_wip():\n    assert True\n", encoding="utf-8"
    )

    # Default head_rev="HEAD" includes committed + uncommitted changes.
    mixed = collect_git_lineage(repo, base_rev, allow_partial=False)
    assert mixed.test_files_added == 1
    assert {fc.path for fc in mixed.files} == {
        "packages/orcia-core/committed.py",
        "packages/orcia-core/wip.py",
        "tests/unit/test_wip.py",
    }

    # Explicit non-HEAD revision must ignore dirty working-tree files.
    historical = collect_git_lineage(repo, base_rev, allow_partial=False, head_rev=part1_rev)
    assert historical.test_files_added == 0
    assert {fc.path for fc in historical.files} == {"packages/orcia-core/committed.py"}
