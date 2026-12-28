"""L2 PG18 integration tests for S12 (`BL-14`, `REQ-14`, `INV-1`).

Verifies on real `pgvector/pgvector:pg18`:
1. `alembic heads` reports a single linear head: `20261226_403 (head)`.
2. All 9 target concurrent FK indexes exist in `pg_indexes` with `pg_index.indisvalid = true`.
3. `alembic downgrade 20261226_402` and `alembic upgrade head` roundtrip cleanly via CLI.
4. `EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)` with `enable_seqscan = off` selects each new
   index with zero forced Seq Scans on `assistant_threads`, `domain_events_outbox`, `kb_chunks`,
   `workflow_runs`, `task_notifications`, `blackboard_snapshots`, and
   `rag_reindexing_pending_ingestions`.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.orchestration._internal.outbox_repository import SQL_LIST_EVENTS_BY_RUN
from orcia_kernel.ids import new_uuid7_str

REPO_ROOT = Path(__file__).resolve().parents[3]
ALEMBIC_INI = "infra/migrations/alembic.ini"

EXPECTED_INDEX_NAMES: tuple[str, ...] = (
    "idx_assistant_threads_workspace_created_at",
    "idx_domain_events_outbox_run_created_at",
    "idx_kb_chunks_workspace_document",
    "idx_kb_chunks_parent_chunk_id",
    "idx_workflow_runs_parent_run_id",
    "idx_workflow_runs_workflow_def_id",
    "idx_task_notifications_run_id",
    "idx_blackboard_snapshots_step_execution_id",
    "idx_rag_reindex_pending_ingestions_job_id",
)


def _alembic_env(sync_url: str) -> dict[str, str]:
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
        "DATABASE_URL": sync_url,
        "ORCIA_ENV_FILE": str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"),
    }


def _run_alembic(sync_url: str, *args: str) -> str:
    alembic_bin = str(Path(sys.executable).parent / "alembic")
    proc = subprocess.run(
        [alembic_bin, "-c", ALEMBIC_INI, *args],
        cwd=REPO_ROOT,
        env=_alembic_env(sync_url),
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip()


async def _fetch_target_index_validity(engine: AsyncEngine) -> dict[str, bool]:
    query = sa.text(
        """
        SELECT
            c.relname AS index_name,
            i.indisvalid AS is_valid
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        JOIN pg_index i ON i.indexrelid = c.oid
        WHERE n.nspname = 'public'
          AND c.relname = ANY(:names)
        """
    )
    async with engine.connect() as conn:
        rows = (await conn.execute(query, {"names": list(EXPECTED_INDEX_NAMES)})).mappings().all()
    return {str(row["index_name"]): bool(row["is_valid"]) for row in rows}


async def _fetch_pg_indexes_names(engine: AsyncEngine) -> set[str]:
    query = sa.text(
        """
        SELECT indexname
        FROM pg_indexes
        WHERE schemaname = 'public'
          AND indexname = ANY(:names)
        """
    )
    async with engine.connect() as conn:
        rows = (await conn.execute(query, {"names": list(EXPECTED_INDEX_NAMES)})).fetchall()
    return {str(row[0]) for row in rows}


@pytest.mark.asyncio
@pytest.mark.story("S12")
async def test_alembic_403_heads_roundtrip_and_index_validity_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify single head `0001_initial_schema`, roundtrip DDL, and `indisvalid = true`."""
    sync_url = isolated_worker_pg18_env.sync_database_url
    heads = _run_alembic(sync_url, "heads")
    assert heads.splitlines() == ["0001_initial_schema (head)"]

    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        assert await _fetch_pg_indexes_names(engine) == set(EXPECTED_INDEX_NAMES)
        validity = await _fetch_target_index_validity(engine)
        assert validity == dict.fromkeys(EXPECTED_INDEX_NAMES, True)

        _run_alembic(sync_url, "downgrade", "base")
        assert await _fetch_pg_indexes_names(engine) == set()

        _run_alembic(sync_url, "upgrade", "head")
        assert await _fetch_pg_indexes_names(engine) == set(EXPECTED_INDEX_NAMES)
        validity_after = await _fetch_target_index_validity(engine)
        assert validity_after == dict.fromkeys(EXPECTED_INDEX_NAMES, True)
    finally:
        await engine.dispose()


@pytest.mark.asyncio
@pytest.mark.story("S12")
async def test_alembic_403_explain_selects_new_fk_indexes_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify `EXPLAIN (ANALYZE, BUFFERS)` with `enable_seqscan = off` selects all 9 indexes."""
    probe_id = new_uuid7_str()
    probe_doc_id = new_uuid7_str()

    # Exact SQL shapes matching production queries (`Q02`, `Q08`, `Q20`) + remaining 6 FK lookups.
    probes: tuple[tuple[str, sa.TextClause, dict[str, object]], ...] = (
        (
            "idx_assistant_threads_workspace_created_at",
            sa.text(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                "SELECT thread_id, workspace_id, folder_id, creator_user_id, title "
                "FROM assistant_threads "
                "WHERE workspace_id = CAST(:workspace_id AS uuid) "
                "ORDER BY created_at ASC"
            ),
            {"workspace_id": probe_id},
        ),
        (
            "idx_domain_events_outbox_run_created_at",
            sa.text(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) {SQL_LIST_EVENTS_BY_RUN.text}"),
            {"run_id": probe_id},
        ),
        (
            "idx_kb_chunks_workspace_document",
            sa.text(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                "SELECT id FROM kb_chunks "
                "WHERE workspace_id = CAST(:workspace_id AS uuid) "
                "AND document_id = CAST(:document_id AS uuid)"
            ),
            {"workspace_id": probe_id, "document_id": probe_doc_id},
        ),
        (
            "idx_kb_chunks_parent_chunk_id",
            sa.text(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                "SELECT id FROM kb_chunks "
                "WHERE parent_chunk_id = CAST(:parent_chunk_id AS uuid)"
            ),
            {"parent_chunk_id": probe_id},
        ),
        (
            "idx_workflow_runs_parent_run_id",
            sa.text(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                "SELECT id FROM workflow_runs "
                "WHERE parent_run_id = CAST(:parent_run_id AS uuid)"
            ),
            {"parent_run_id": probe_id},
        ),
        (
            "idx_workflow_runs_workflow_def_id",
            sa.text(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                "SELECT id FROM workflow_runs "
                "WHERE workflow_def_id = CAST(:workflow_def_id AS uuid)"
            ),
            {"workflow_def_id": probe_id},
        ),
        (
            "idx_task_notifications_run_id",
            sa.text(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                "SELECT id FROM task_notifications "
                "WHERE run_id = CAST(:run_id AS uuid)"
            ),
            {"run_id": probe_id},
        ),
        (
            "idx_blackboard_snapshots_step_execution_id",
            sa.text(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                "SELECT id FROM blackboard_snapshots "
                "WHERE step_execution_id = CAST(:step_execution_id AS uuid)"
            ),
            {"step_execution_id": probe_id},
        ),
        (
            "idx_rag_reindex_pending_ingestions_job_id",
            sa.text(
                "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) "
                "SELECT id FROM rag_reindexing_pending_ingestions "
                "WHERE job_id = CAST(:job_id AS uuid)"
            ),
            {"job_id": probe_id},
        ),
    )

    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        for expected_index, explain_sql, params in probes:
            async with engine.connect() as conn, conn.begin() as tx:
                await conn.execute(sa.text("SET TRANSACTION READ ONLY"))
                await conn.execute(sa.text("SET LOCAL enable_seqscan = off"))
                plan_lines = [
                    str(row[0]) for row in (await conn.execute(explain_sql, params)).fetchall()
                ]
                await tx.rollback()
            plan = "\n".join(plan_lines)
            assert expected_index in plan, f"Expected {expected_index} in plan:\n{plan}"
            assert "Seq Scan" not in plan, f"Unexpected Seq Scan for {expected_index}:\n{plan}"
    finally:
        await engine.dispose()
