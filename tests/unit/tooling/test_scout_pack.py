"""Unit tests for `scripts/scout_pack.py` and Tier-1 SSOT matching (`tier1_risk.py`)."""

from __future__ import annotations

from pathlib import Path

import pytest
from scripts.agent_check_lib.tier1_risk import TIER1_DOMAIN_SPECS, match_tier1_domain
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
