"""Unit tests for Story 19.5 Alembic migration (`AD-24.5`, `D5`, `D6`)."""

from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock


def test_alembic_migration_story_19_5_upgrade_downgrade() -> None:
    """Verify baseline migration 0001_initial_schema keeps LLM usage col & global unique index."""
    mig_path = Path("infra/migrations/versions/0001_initial_schema.py")
    spec = importlib.util.spec_from_file_location("mig_0001_initial", mig_path)
    assert spec is not None and spec.loader is not None
    mig_mod: Any = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig_mod)

    baseline_pkg: Any = importlib.import_module("baseline")

    assert mig_mod.revision == "0001_initial_schema"
    assert mig_mod.down_revision is None

    mock_op = MagicMock()
    orig_op = baseline_pkg.op
    baseline_pkg.op = mock_op
    try:
        # Test upgrade
        mig_mod.upgrade()
        assert mock_op.execute.call_count == len(baseline_pkg.UPGRADE_STATEMENTS)
        upgrade_sql = " ".join(
            " ".join(str(call[0][0]).split()) for call in mock_op.execute.call_args_list
        )
        assert "usage character varying(32)" in upgrade_sql
        assert "idx_llm_tier_mappings_single_active_global_embedding" in upgrade_sql
        assert "usage IN ('chat', 'embedding')" in upgrade_sql
        assert "WHERE (((usage)::text = 'embedding'::text)" in upgrade_sql

        mock_op.reset_mock()

        # Test downgrade
        mig_mod.downgrade()
        assert mock_op.execute.call_count == len(baseline_pkg.TEARDOWN_STATEMENTS)
        downgrade_sql = " ".join(str(call[0][0]) for call in mock_op.execute.call_args_list)
        assert "DROP TABLE IF EXISTS public.workspace_llm_tier_mappings" in downgrade_sql
    finally:
        baseline_pkg.op = orig_op
