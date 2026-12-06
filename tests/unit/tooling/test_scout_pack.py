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
