"""Unit tests for `scripts/scout_pack.py` and Tier-1 SSOT matching (`tier1_risk.py`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from scripts.agent_check_lib.changes import normalize_file_args, normalize_rel_posix_path
from scripts.agent_check_lib.gate_contracts import _norm_rel
from scripts.agent_check_lib.playwright_shards import _normalize_spec_rel
from scripts.agent_check_lib.tier1_risk import TIER1_DOMAIN_SPECS, match_tier1_domain
from scripts.preflight_story_scope import (
    _normalize_candidate,
    evaluate_story_scope,
    load_impact_json,
)
from scripts.scout_pack import build_scout_pack
from scripts.scout_pack import main as scout_pack_main

from scripts import scout_pack as scout_pack_mod


@pytest.mark.parametrize(
    ("raw_path", "expected_domain"),
    [
        ("./apps\\api\\src\\orcia_api\\routers\\auth.py", "auth_iam"),
        ("./packages/orcia-core/src/orcia_core/storage/claim_check.py", "core_worker_packs_rag"),
        ("packages\\orcia-core\\src\\orcia_core\\permissions\\hierarchical_rbac.py", "auth_iam"),
        ("apps/web/src/App.tsx", None),
    ],
)
def test_match_tier1_domain_normalizes_slashes_and_dot_prefix(
    raw_path: str, expected_domain: str | None
) -> None:
    assert match_tier1_domain(raw_path) == expected_domain


@pytest.mark.parametrize(
    ("target_rel", "expect_tier1"),
    [
        ("apps/api/src/orcia_api/routers/auth.py", True),
        ("apps/api/src/orcia_api/routers/_org_units_helpers.py", True),
        ("packages/orcia-core/src/orcia_core/storage/entity_delete_tx.py", True),
        ("packages/orcia-core/src/orcia_core/permissions/_broker_access_channel.py", True),
        ("packages/orcia-core/src/orcia_core/orchestration/assistant_folders_and_sharing.py", True),
        (
            "packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_org_units_mutations.py",
            True,
        ),
        ("packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units_queries.py", True),
        ("packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_declarative_packs.py", True),
        ("packages/orcia-core/src/orcia_core/workflows/_internal/sql_vsm_v2.py", True),
        ("packages/orcia-core/src/orcia_core/packs/_internal/_sql_pack_composer_scope.py", True),
        ("apps/worker/src/orcia_worker/trigger_dispatcher_daemon.py", True),
        ("apps/api/src/orcia_api/dependencies/finops_and_triggers.py", True),
        ("packages/orcia-core/src/orcia_core/storage/claim_check.py", True),
        ("packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_steps.py", True),
        ("apps/api/src/orcia_api/routers/assistant_llm_bridge.py", True),
        ("apps/api/src/orcia_api/routers/_assistant_llm_stream.py", True),
        ("packages/orcia-core/src/orcia_core/common/text.py", False),
        ("apps/web/src/App.tsx", False),
    ],
)
def test_build_scout_pack_tags_tier1_modules_from_ssot(
    tmp_path: Path, target_rel: str, expect_tier1: bool
) -> None:
    target_file = tmp_path / target_rel
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text("VALUE = 1\n", encoding="utf-8")

    pack = build_scout_pack(tmp_path, targets=[target_rel], queries=[])
    if expect_tier1:
        assert "Tier-1 (branches>=80%, mutmut>=75%)" in pack
        assert f"- **Tier-1 Files**: `{target_rel}`" in pack
        assert match_tier1_domain(target_rel) in TIER1_DOMAIN_SPECS
    else:
        assert "Standard (diff-cover>=80%)" in pack
        assert "**Tier-1 Files**" not in pack


@pytest.mark.parametrize(
    ("raw_path", "expected"),
    [
        ("", ""),
        ("   ", ""),
        (".", "."),
        ("./.", "."),
        ("./", ""),
        ("/", ""),
        (".github/workflows/ci.yml", ".github/workflows/ci.yml"),
        ("./.github/workflows/ci.yml", ".github/workflows/ci.yml"),
        ("././.github/workflows/ci.yml", ".github/workflows/ci.yml"),
        (".\\.github\\workflows\\ci.yml", ".github/workflows/ci.yml"),
        ("/./.github/workflows/ci.yml", ".github/workflows/ci.yml"),
        ("./apps\\api\\src\\orcia_api\\routers\\auth.py", "apps/api/src/orcia_api/routers/auth.py"),
    ],
)
def test_normalize_rel_posix_path_preserves_leading_dots_and_bare_dot(
    raw_path: str, expected: str
) -> None:
    assert normalize_rel_posix_path(raw_path) == expected
    assert _norm_rel(raw_path) == expected


def test_scout_pack_and_preflight_preserve_leading_dot_paths(tmp_path: Path) -> None:
    ci_file = tmp_path / ".github" / "workflows" / "ci.yml"
    ci_file.parent.mkdir(parents=True, exist_ok=True)
    ci_file.write_text("name: CI\n", encoding="utf-8")

    targets = normalize_file_args(
        tmp_path,
        [
            ".github/workflows/ci.yml",
            "././.github/workflows/ci.yml",
            ".\\.github\\workflows\\ci.yml",
        ],
    )
    assert targets == [".github/workflows/ci.yml"]
    pack = build_scout_pack(tmp_path, targets=targets, queries=[])
    assert "`.github/workflows/ci.yml` (`1` L, compact)" in pack
    assert "missing on disk" not in pack

    assert _normalize_candidate("././.github/workflows/ci.yml") == ".github/workflows/ci.yml"
    assert _normalize_candidate("/tmp/x.py") is None
    assert _normalize_candidate(r"\tmp\x.py") is None
    assert (
        _normalize_spec_rel("././apps\\web\\e2e\\smoke.spec.ts", "apps/web/e2e")
        == "apps/web/e2e/smoke.spec.ts"
    )


def test_preflight_load_impact_json_and_scope_normalize_and_dedup_dot_paths(tmp_path: Path) -> None:
    ci_file = tmp_path / ".github" / "workflows" / "ci.yml"
    ci_file.parent.mkdir(parents=True, exist_ok=True)
    ci_file.write_text("name: CI\n", encoding="utf-8")

    story = tmp_path / "story.md"
    story.write_text("Update `.github/workflows/ci.yml`.\n", encoding="utf-8")

    impact_json = tmp_path / "impact.json"
    impact_json.write_text(
        json.dumps(["./.github/workflows/ci.yml", r".\.github\workflows\ci.yml"]),
        encoding="utf-8",
    )
    assert load_impact_json(impact_json) == {".github/workflows/ci.yml"}

    verdict = evaluate_story_scope(
        story_path=story,
        repo_root=tmp_path,
        impact_json=impact_json,
        impact_files=["./.github/workflows/ci.yml", r".\.github\workflows\ci.yml"],
        max_files=1,
    )
    assert verdict["passed"] is True
    assert verdict["estimated_files"] == 1
    assert verdict["missing_paths"] == []


def test_scout_pack_story_with_frontmatter_writes_tmp_pack_and_freshness_header(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for rel in (
        "scripts/alpha_mod.py",
        "scripts/dep_helper.py",
        "scripts/scope_target.py",
        "scripts/ignored_note.py",
    ):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("def run_task() -> int:\n    return 1\n", encoding="utf-8")

    story = tmp_path / "docs" / "story-orc-99-plan.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text(
        "---\n"
        "story_id: ORC-99\n"
        "title: Harden Billing Flow\n"
        "covers:\n"
        "  - CAP-BILLING\n"
        "depends_on:\n"
        "  - ORC-01\n"
        "  - story-1.2\n"
        "  - scripts/dep_helper.py\n"
        "context:\n"
        "  - scripts/alpha_mod.py\n"
        "---\n"
        "## Context\n"
        "Do not pull `scripts/ignored_note.py` from Context.\n"
        "## Target Files\n"
        "- `scripts/scope_target.py` (update)\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(scout_pack_mod, "resolve_repo_root", lambda _start: tmp_path)
    monkeypatch.setattr(
        scout_pack_mod,
        "normalize_file_args",
        lambda *_a, **_kw: pytest.fail("must not auto-detect git dirty files when --story used"),
    )

    rc = scout_pack_main(["--story", "docs/story-orc-99-plan.md"])
    assert rc == 0
    stdout = capsys.readouterr().out
    assert ".agent_check/tmp/scout_pack-orc-99.md" in stdout

    out_file = tmp_path / ".agent_check" / "tmp" / "scout_pack-orc-99.md"
    assert out_file.is_file()
    content = out_file.read_text(encoding="utf-8")
    assert "- **Generated At (UTC)**: `" in content
    assert "- **Story Source**: `docs/story-orc-99-plan.md`" in content
    assert "- **Story ID**: `orc-99`" in content
    assert "`scripts/alpha_mod.py`" in content
    assert "`scripts/dep_helper.py`" in content
    assert "`scripts/scope_target.py`" in content
    assert "scripts/ignored_note.py" not in content
    assert "ORC-01" not in content
    for token in ("harden", "billing", "flow", "orc", "dep", "helper"):
        assert token in content


def test_scout_pack_story_without_frontmatter_derives_id_from_plan_stem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "scripts" / "scope_only.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("X = 1\n", encoding="utf-8")
    extra = tmp_path / "scripts" / "extra_target.py"
    extra.write_text("Y = 2\n", encoding="utf-8")

    story = tmp_path / "Story_ORC 03-plan.md"
    story.write_text(
        "## Notes\nIgnore `scripts/unrelated.py`.\n## Scope\n- `scripts/scope_only.py`\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(scout_pack_mod, "resolve_repo_root", lambda _start: tmp_path)
    rc = scout_pack_main(
        ["--story", str(story), "--targets", "scripts/extra_target.py", "--query", "customtok"]
    )
    assert rc == 0

    out_file = tmp_path / ".agent_check" / "tmp" / "scout_pack-story_orc-03.md"
    assert out_file.is_file()
    content = out_file.read_text(encoding="utf-8")
    assert "- **Story ID**: `story_orc-03`" in content
    assert "`scripts/scope_only.py`" in content
    assert "`scripts/extra_target.py`" in content
    assert "customtok" in content
    assert "scripts/unrelated.py" not in content


@pytest.mark.parametrize(
    ("story_name", "story_body", "expected_err"),
    [
        ("missing.md", None, "Story file not found"),
        (
            "empty.md",
            "---\nstory_id: empty\ntitle: No Paths\n---\n## Notes\nNothing.\n",
            "No target",
        ),
        ("dir_case", None, "Story file not found"),
    ],
)
def test_scout_pack_story_exits_2_on_missing_invalid_or_empty_targets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    story_name: str,
    story_body: str | None,
    expected_err: str,
) -> None:
    monkeypatch.setattr(scout_pack_mod, "resolve_repo_root", lambda _start: tmp_path)
    story_path = tmp_path / story_name
    if story_name == "dir_case":
        story_path.mkdir()
    elif story_body is not None:
        story_path.write_text(story_body, encoding="utf-8")

    rc = scout_pack_main(["--story", str(story_path)])
    assert rc == 2
    err = capsys.readouterr().err
    assert expected_err in err
    assert not (tmp_path / ".agent_check").exists()


def test_scout_pack_preserves_default_out_without_story(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "scripts" / "plain.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("Z = 3\n", encoding="utf-8")

    monkeypatch.setattr(scout_pack_mod, "resolve_repo_root", lambda _start: tmp_path)
    rc = scout_pack_main(["--targets", "scripts/plain.py"])
    assert rc == 0

    default_out = tmp_path / ".agent_check" / "scout_pack.md"
    assert default_out.is_file()
    content = default_out.read_text(encoding="utf-8")
    assert "**Generated At (UTC)**" not in content
    assert "**Story ID**" not in content


def test_scout_pack_filters_diff_excluded_archive_targets_and_keeps_prefix_collision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    (tmp_path / "_bmad" / "custom").mkdir(parents=True)
    (tmp_path / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        (repo_root / "_bmad" / "custom" / "eng-guardrails.toml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    for rel in (
        "scripts/active_mod.py",
        "docs/implementation-artifacts/archive-v60/keep.md",
        "docs/implementation-artifacts/archive-v6/old.md",
        "docs/implementation-artifacts/bmad/archive/ep.md",
    ):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("X = 1\n", encoding="utf-8")

    story = tmp_path / "docs" / "story-1-plan.md"
    story.write_text(
        "---\nstory_id: s1\ntitle: Archive Guard\ncontext:\n"
        "  - docs/implementation-artifacts/archive-v6/old.md\n"
        "  - docs/implementation-artifacts/bmad/archive/ep.md\n"
        "---\n## Target Files\n"
        "- `scripts/active_mod.py`\n"
        "- `docs/implementation-artifacts/archive-v60/keep.md`\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(scout_pack_mod, "resolve_repo_root", lambda _start: tmp_path)
    rc = scout_pack_main(
        [
            "--story",
            "docs/story-1-plan.md",
            "--targets",
            "docs/implementation-artifacts/archive-v6/extra.md",
        ]
    )
    assert rc == 0
    stdout = capsys.readouterr().out
    assert "2 target(s)" in stdout
    content = (tmp_path / ".agent_check" / "tmp" / "scout_pack-s1.md").read_text(encoding="utf-8")
    assert "- **Targets**: `2`" in content
    assert "- **Scope Ceiling**: `2/15`" in content
    assert "`scripts/active_mod.py`" in content
    assert "`docs/implementation-artifacts/archive-v60/keep.md`" in content
    for excluded in ("archive-v6/old.md", "archive-v6/extra.md", "bmad/archive/ep.md"):
        assert excluded not in content

    direct = build_scout_pack(
        tmp_path,
        targets=["scripts/active_mod.py", "docs/implementation-artifacts/archive-v6/old.md"],
        queries=[],
    )
    assert "- **Targets**: `1`" in direct
    assert "archive-v6/old.md" not in direct


def test_build_scout_pack_emits_1b_blast_radius_and_flags_tier1_neighbors(tmp_path: Path) -> None:
    for rel, body in (
        (
            "packages/orcia-core/src/orcia_core/common/dep.py",
            "def leaf() -> int:\n    return 1\n",
        ),
        (
            "packages/orcia-core/src/orcia_core/common/helper.py",
            "from orcia_core.common.dep import leaf\n\ndef compute() -> int:\n    return leaf()\n",
        ),
        (
            "apps/api/src/orcia_api/routers/_assistant_llm_stream.py",
            "from orcia_core.common.helper import compute\n"
            "def stream() -> int:\n    return compute()\n",
        ),
    ):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")

    pack = build_scout_pack(
        tmp_path,
        targets=["packages/orcia-core/src/orcia_core/common/helper.py"],
        queries=[],
    )
    assert "## 1b. Transitive Blast Radius (1-hop)" in pack
    assert "Tier-1 (branches>=80%, mutmut>=75%)" in pack
    assert "**Tier-1 Files**" not in pack
    assert "**Tier-1 1-Hop Neighbors**" in pack
    assert (
        "`apps/api/src/orcia_api/routers/_assistant_llm_stream.py` **[TIER-1: llm_safety]**" in pack
    )
    assert "`packages/orcia-core/src/orcia_core/common/dep.py`" in pack
