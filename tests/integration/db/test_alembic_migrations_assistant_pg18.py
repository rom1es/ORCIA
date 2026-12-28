"""Layer 2 Alembic assistant schema migrations (`20261122_264a` & `20261122_267`) on PG18."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
import sqlalchemy as sa
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

REPO_ROOT = Path(__file__).resolve().parents[3]


def _alembic_env(pg_url: str) -> dict[str, str]:
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
        "DATABASE_URL": pg_url,
        "ORCIA_ENV_FILE": str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"),
    }


def _run_alembic(pg_url: str, *args: str) -> None:
    alembic_bin = str(Path(sys.executable).with_name("alembic"))
    proc = subprocess.run(
        [alembic_bin, "-c", "infra/migrations/alembic.ini", *args],
        cwd=REPO_ROOT,
        env=_alembic_env(pg_url),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"{proc.stdout}\n{proc.stderr}"
    assert "No path_separator found in configuration" not in proc.stderr


def _inspect_26_4a_schema(sync_url: str) -> tuple[set[str], set[str], str]:
    """Query PG18 `information_schema.tables`, `pg_indexes`, and outbox check constraint."""
    engine = sa.create_engine(sync_url)
    try:
        with engine.connect() as conn:
            tbl_rows = (
                conn.execute(
                    sa.text(
                        "SELECT table_name FROM information_schema.tables "
                        "WHERE table_schema = 'public'"
                    )
                )
                .scalars()
                .all()
            )
            idx_rows = (
                conn.execute(
                    sa.text(
                        "SELECT indexname FROM pg_indexes "
                        "WHERE schemaname = 'public' "
                        "AND tablename = 'workspace_llm_tier_mappings'"
                    )
                )
                .scalars()
                .all()
            )
            check_def = conn.execute(
                sa.text(
                    "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                    "WHERE conname = 'domain_events_outbox_event_type_check'"
                )
            ).scalar_one_or_none()
        return set(tbl_rows), set(idx_rows), str(check_def or "")
    finally:
        engine.dispose()


def _inspect_26_7_catalog(
    sync_url: str,
) -> tuple[str, set[str], tuple[str, int | None, str] | None, set[str], str | None]:
    """Inspect PG18 `alembic_version`, tables, `execution_profile` column, indexes, and check."""
    engine = sa.create_engine(sync_url)
    try:
        with engine.connect() as conn:
            version_num = str(
                conn.execute(
                    sa.text("SELECT version_num FROM alembic_version")
                ).scalar_one_or_none()
                or ""
            )
            tables = set(
                conn.execute(
                    sa.text(
                        "SELECT table_name FROM information_schema.tables "
                        "WHERE table_schema = 'public'"
                    )
                )
                .scalars()
                .all()
            )
            col_row = conn.execute(
                sa.text(
                    "SELECT data_type, character_maximum_length, is_nullable "
                    "FROM information_schema.columns "
                    "WHERE table_schema = 'public' "
                    "AND table_name = 'reflexive_execution_sessions' "
                    "AND column_name = 'execution_profile'"
                )
            ).fetchone()
            exec_col = (
                (
                    str(col_row[0]),
                    int(col_row[1]) if col_row[1] is not None else None,
                    str(col_row[2]),
                )
                if col_row is not None
                else None
            )
            indexes = set(
                conn.execute(
                    sa.text(
                        "SELECT indexname FROM pg_indexes "
                        "WHERE schemaname = 'public' "
                        "AND tablename = 'reflexive_execution_sessions'"
                    )
                )
                .scalars()
                .all()
            )
            check_def = conn.execute(
                sa.text(
                    "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                    "WHERE conname = 'ck_reflexive_exec_sessions_profile'"
                )
            ).scalar_one_or_none()
        return version_num, tables, exec_col, indexes, str(check_def) if check_def else None
    finally:
        engine.dispose()


@pytest.mark.story("26.4a")
def test_alembic_26_4a_upgrade_downgrade_upgrade_reversibility(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify Story 26.4a Alembic migration cleanly downgrades and re-upgrades on PG18."""
    pg_url = isolated_worker_pg18_env.async_database_url
    sync_url = isolated_worker_pg18_env.sync_database_url

    _run_alembic(pg_url, "downgrade", "base")
    tables_down, indexes_down, outbox_check_down = _inspect_26_4a_schema(sync_url)
    assert "assistant_thread_messages" not in tables_down
    assert "workspace_llm_tier_mappings" not in tables_down
    assert "domain_events_outbox" not in tables_down
    assert "idx_llm_tier_mappings_active_chat_lookup" not in indexes_down
    assert "AssistantTurnStarted" not in outbox_check_down

    _run_alembic(pg_url, "upgrade", "head")
    tables_up, indexes_up, outbox_check_up = _inspect_26_4a_schema(sync_url)
    assert {
        "workspace_llm_tier_mappings",
        "domain_events_outbox",
        "assistant_thread_messages",
    } <= tables_up
    assert {
        "idx_llm_tier_mappings_active_chat_lookup",
        "idx_llm_tier_mappings_scope_tier_active",
        "idx_llm_tier_mappings_single_active_global_embedding",
    } <= indexes_up
    assert "AssistantTurnStarted" in outbox_check_up


@pytest.mark.story("26.7")
def test_story_26_7_alembic_upgrade_downgrade_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify `20261122_267` Alembic `downgrade` -> `20261122_266a` -> `upgrade head` on PG18."""
    pg_url = isolated_worker_pg18_env.async_database_url
    sync_url = isolated_worker_pg18_env.sync_database_url

    _run_alembic(pg_url, "downgrade", "base")
    ver_down, tbls_down, col_down, idx_down, ck_down = _inspect_26_7_catalog(sync_url)
    assert ver_down == ""
    assert "reflexive_execution_sessions" not in tbls_down
    assert "workflow_v2_runs" not in tbls_down
    assert "workspace_pack_activations" not in tbls_down
    assert col_down is None
    assert "ix_reflexive_exec_sessions_profile_ws" not in idx_down
    assert ck_down is None

    _run_alembic(pg_url, "upgrade", "head")
    ver_up, tbls_up, col_up, idx_up, ck_up = _inspect_26_7_catalog(sync_url)
    assert ver_up == "0001_initial_schema"
    assert {
        "reflexive_execution_sessions",
        "workflow_v2_runs",
        "declarative_pack_bundles",
        "workspace_pack_activations",
    } <= tbls_up
    assert col_up == ("character varying", 24, "NO")
    assert "ix_reflexive_exec_sessions_profile_ws" in idx_up
    assert ck_up is not None and "PROCESS" in ck_up and "ASSISTANT" in ck_up
