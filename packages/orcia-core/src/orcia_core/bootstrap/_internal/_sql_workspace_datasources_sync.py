"""PostgreSQL 18 manual sync & active embedding guard for Workspace Datasources (`Story 25.5`)."""

from __future__ import annotations

import hashlib
import inspect
from collections.abc import Awaitable, Callable
from contextlib import suppress
from dataclasses import replace
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from orcia_core.bootstrap._internal.sql_iam_account_helpers import (
    ensure_iam_accounts_schema,
)
from orcia_core.bootstrap._internal.sql_workspace_datasources_queries import (
    _RETURNING_COLS,
    _SELECT_DATASOURCES_SQL,
    build_datasource_record_from_conn,
    ensure_workspace_datasources_schema,
)
from orcia_core.kernel import new_uuid7_str
from orcia_core.observability.logging import get_logger
from orcia_core.permissions.errors import ResourceNotFoundError
from orcia_core.permissions.workspace_sources_governance import WorkspaceDatasourceRecord
from orcia_core.rag.errors import (
    NoActiveEmbeddingModelError,
    RagReindexInProgressError,
)

logger = get_logger("orcia.core.workspace_datasources.sync")


def compute_datasource_sync_lock_key(datasource_id: str | UUID) -> int:
    """Compute a deterministic signed 64-bit PostgreSQL advisory lock key for `datasource_id`."""
    normalized = str(datasource_id).strip().lower().encode("utf-8")
    digest = hashlib.blake2b(b"orcia:datasource_sync:" + normalized, digest_size=8).digest()
    return int.from_bytes(digest, "big", signed=True)


async def mark_datasource_dispatch_failed_on_postgres18(
    engine: AsyncEngine,
    *,
    workspace_id: str,
    datasource_id: str,
    conn: AsyncConnection | None = None,
) -> WorkspaceDatasourceRecord | None:
    """Compensate a datasource row to `SYNC_ERROR`/`ERROR` after post-commit enqueue failure."""
    try:
        wid_uuid = UUID(workspace_id.strip())
        ds_uuid = UUID(datasource_id.strip())
    except (ValueError, AttributeError):
        return None

    async def _run_update(target_conn: AsyncConnection) -> WorkspaceDatasourceRecord | None:
        async with target_conn.begin():
            row = (
                await target_conn.execute(
                    sa.text(
                        f"""
                        UPDATE workspace_datasources
                        SET freshness_status = 'SYNC_ERROR',
                            codegraph_status = CASE
                                WHEN codegraph_enabled
                                    AND codegraph_status != 'PAUSED_REFERENT_RENEWAL_REQUIRED'
                                THEN 'ERROR'
                                ELSE codegraph_status
                            END
                        WHERE id = :ds_id AND workspace_id = :wid
                        RETURNING {_RETURNING_COLS}
                        """
                    ),
                    {"ds_id": ds_uuid, "wid": wid_uuid},
                )
            ).fetchone()
            if row is None:
                return None
            return await build_datasource_record_from_conn(target_conn, row, wid_uuid)

    if conn is not None:
        return await _run_update(conn)
    async with engine.connect() as owned_conn:
        return await _run_update(owned_conn)


async def has_active_global_embedding_model_on_conn(conn: AsyncConnection) -> bool:
    """Return True if an active GLOBAL embedding model mapping exists in PG18."""
    table_exists = (
        await conn.execute(sa.text("SELECT to_regclass('workspace_llm_tier_mappings')"))
    ).scalar()
    if table_exists is None:
        return False
    active_model = (
        await conn.execute(
            sa.text(
                """
                SELECT id FROM workspace_llm_tier_mappings
                WHERE usage = 'embedding' AND is_active = TRUE AND scope_level = 'GLOBAL'
                LIMIT 1;
                """
            )
        )
    ).fetchone()
    return active_model is not None


async def assert_active_global_embedding_model_for_rag_source(
    conn: AsyncConnection,
    *,
    source_nature: str,
    instance: str | None = None,
) -> None:
    """Reject non-SOURCE_CODE datasource mutations when no GLOBAL embedding model is active."""
    if source_nature == "SOURCE_CODE":
        return
    if not await has_active_global_embedding_model_on_conn(conn):
        raise NoActiveEmbeddingModelError(
            detail_code="ERR_NO_ACTIVE_EMBEDDING_MODEL_DETAIL",
            instance=instance,
        )


async def trigger_workspace_datasource_sync_on_postgres18(
    engine: AsyncEngine,
    *,
    workspace_id: str,
    datasource_id: str,
    instance: str | None = None,
    on_source_code_committed: (
        Callable[[WorkspaceDatasourceRecord], Awaitable[None] | None] | None
    ) = None,
) -> WorkspaceDatasourceRecord:
    """Trigger manual sync under a pinned-connection `pg_try_advisory_lock`."""
    try:
        wid_uuid = UUID(workspace_id.strip())
        ds_uuid = UUID(datasource_id.strip())
    except (ValueError, AttributeError):
        raise ResourceNotFoundError(instance=instance) from None

    lock_key = compute_datasource_sync_lock_key(ds_uuid)

    async with engine.connect() as conn:
        acquired = False
        try:
            acquired = bool(
                (
                    await conn.execute(
                        sa.text("SELECT pg_try_advisory_lock(:k)"),
                        {"k": lock_key},
                    )
                ).scalar()
            )
            await conn.commit()

            if not acquired:
                async with conn.begin():
                    await ensure_workspace_datasources_schema(conn)
                    await ensure_iam_accounts_schema(conn)
                    contended_row = (
                        await conn.execute(
                            sa.text(
                                f"{_SELECT_DATASOURCES_SQL} "
                                "WHERE id = :ds_id AND workspace_id = :wid"
                            ),
                            {"ds_id": ds_uuid, "wid": wid_uuid},
                        )
                    ).fetchone()
                    if contended_row is None:
                        raise ResourceNotFoundError(instance=instance)
                    contended_rec = await build_datasource_record_from_conn(
                        conn, contended_row, wid_uuid
                    )
                if contended_rec.source_nature == "SOURCE_CODE":
                    if (
                        contended_rec.codegraph_enabled
                        and contended_rec.codegraph_status != "PAUSED_REFERENT_RENEWAL_REQUIRED"
                    ):
                        return replace(contended_rec, codegraph_status="INDEXING")
                    return contended_rec
                await conn.execute(sa.text("SELECT pg_advisory_lock(:k)"), {"k": lock_key})
                acquired = True
                await conn.commit()

            no_model_needed = False
            is_source_code = False
            record: WorkspaceDatasourceRecord | None = None

            async with conn.begin():
                await ensure_workspace_datasources_schema(conn)
                await ensure_iam_accounts_schema(conn)

                current = (
                    await conn.execute(
                        sa.text(
                            f"{_SELECT_DATASOURCES_SQL} "
                            "WHERE id = :ds_id AND workspace_id = :wid FOR UPDATE"
                        ),
                        {"ds_id": ds_uuid, "wid": wid_uuid},
                    )
                ).fetchone()
                if current is None:
                    raise ResourceNotFoundError(instance=instance)

                current_nature = str(current[10] or "DOCUMENT_KB")
                is_source_code = current_nature == "SOURCE_CODE"
                reindex_in_progress_job: tuple[str, int] | None = None
                if not is_source_code:
                    if not await has_active_global_embedding_model_on_conn(conn):
                        await conn.execute(
                            sa.text(
                                """
                                UPDATE workspace_datasources
                                SET freshness_status = 'AWAITING_EMBEDDING_MODEL'
                                WHERE id = :ds_id AND workspace_id = :wid
                                """
                            ),
                            {"ds_id": ds_uuid, "wid": wid_uuid},
                        )
                        no_model_needed = True
                    else:
                        reindex_tbl = (
                            await conn.execute(sa.text("SELECT to_regclass('rag_reindexing_jobs')"))
                        ).scalar()
                        active_reindex = (
                            (
                                await conn.execute(
                                    sa.text(
                                        """
                                        SELECT id, progress_percentage FROM rag_reindexing_jobs
                                        WHERE status IN ('PENDING', 'IN_PROGRESS')
                                        ORDER BY created_at DESC
                                        LIMIT 1;
                                        """
                                    )
                                )
                            ).fetchone()
                            if reindex_tbl is not None
                            else None
                        )
                        if active_reindex is not None:
                            reindex_in_progress_job = (
                                str(active_reindex[0]),
                                int(active_reindex[1]),
                            )
                            pending_ing_id = new_uuid7_str()
                            await conn.execute(
                                sa.text(
                                    """
                                    INSERT INTO rag_reindexing_pending_ingestions (
                                        id, workspace_id, datasource_id, job_id,
                                        payload_jsonb, status, created_at
                                    ) VALUES (
                                        :id, :wid, :ds_id, :job_id,
                                        '{"reason": "sync_during_reindex"}'::jsonb,
                                        'PENDING', NOW()
                                    )
                                    """
                                ),
                                {
                                    "id": UUID(pending_ing_id),
                                    "wid": wid_uuid,
                                    "ds_id": ds_uuid,
                                    "job_id": UUID(str(active_reindex[0])),
                                },
                            )

                if reindex_in_progress_job is not None:
                    job_id_str, prog_pct = reindex_in_progress_job
                    raise RagReindexInProgressError(
                        progress_percentage=prog_pct,
                        job_id=job_id_str,
                        instance=instance,
                        detail_code="ERR_RAG_REINDEX_DOC_SYNC_QUEUED",
                        detail_params={"progress": prog_pct},
                    )

                if not no_model_needed and not is_source_code:
                    row = (
                        await conn.execute(
                            sa.text(
                                f"""
                                UPDATE workspace_datasources
                                SET last_sync_at = NOW(),
                                    freshness_status = 'SYNCED',
                                    codegraph_status = CASE
                                        WHEN codegraph_enabled
                                            AND codegraph_status
                                                != 'PAUSED_REFERENT_RENEWAL_REQUIRED'
                                        THEN 'READY'
                                        ELSE codegraph_status
                                    END,
                                    codegraph_last_indexed_at = CASE
                                        WHEN codegraph_enabled THEN NOW()
                                        ELSE codegraph_last_indexed_at
                                    END
                                WHERE id = :ds_id AND workspace_id = :wid
                                RETURNING {_RETURNING_COLS}
                                """
                            ),
                            {"ds_id": ds_uuid, "wid": wid_uuid},
                        )
                    ).fetchone()
                    assert row is not None
                    record = await build_datasource_record_from_conn(conn, row, wid_uuid)
                elif not no_model_needed and is_source_code:
                    row = (
                        await conn.execute(
                            sa.text(
                                f"""
                                UPDATE workspace_datasources
                                SET freshness_status = CASE
                                        WHEN freshness_status IN ('SYNCED', 'SYNC_ERROR')
                                        THEN 'STALE'
                                        ELSE freshness_status
                                    END,
                                    codegraph_status = CASE
                                        WHEN codegraph_enabled
                                            AND codegraph_status
                                                != 'PAUSED_REFERENT_RENEWAL_REQUIRED'
                                        THEN 'INDEXING'
                                        ELSE codegraph_status
                                    END
                                WHERE id = :ds_id AND workspace_id = :wid
                                RETURNING {_RETURNING_COLS}
                                """
                            ),
                            {"ds_id": ds_uuid, "wid": wid_uuid},
                        )
                    ).fetchone()
                    assert row is not None
                    record = await build_datasource_record_from_conn(conn, row, wid_uuid)

            if no_model_needed:
                raise NoActiveEmbeddingModelError(
                    detail_code="ERR_NO_ACTIVE_EMBEDDING_MODEL_SYNC_BLOCKED",
                    instance=instance,
                )

            assert record is not None
            if is_source_code and on_source_code_committed is not None:
                try:
                    maybe_awaitable = on_source_code_committed(record)
                    if inspect.isawaitable(maybe_awaitable):
                        await maybe_awaitable
                except Exception as exc:
                    logger.error(
                        "workspace_datasource_sync_dispatch_failed",
                        reason="BROKER_DISPATCH_FAILED",
                        workspace_id=str(wid_uuid),
                        datasource_id=str(ds_uuid),
                        error_type=type(exc).__name__,
                    )
                    compensated = await mark_datasource_dispatch_failed_on_postgres18(
                        engine,
                        workspace_id=str(wid_uuid),
                        datasource_id=str(ds_uuid),
                        conn=conn,
                    )
                    return compensated if compensated is not None else record
            return record
        finally:
            if acquired:
                try:
                    if conn.in_transaction():
                        await conn.rollback()
                    await conn.execute(sa.text("SELECT pg_advisory_unlock(:k)"), {"k": lock_key})
                    await conn.commit()
                except BaseException as unlock_exc:
                    if isinstance(unlock_exc, Exception):
                        logger.warning(
                            "workspace_datasource_sync_advisory_unlock_failed",
                            datasource_id=str(ds_uuid),
                            error_type=type(unlock_exc).__name__,
                        )
                    with suppress(Exception):
                        await conn.invalidate()
                    if not isinstance(unlock_exc, Exception):
                        raise
            elif conn.in_transaction():
                with suppress(BaseException):
                    await conn.invalidate()


__all__ = [
    "assert_active_global_embedding_model_for_rag_source",
    "compute_datasource_sync_lock_key",
    "has_active_global_embedding_model_on_conn",
    "mark_datasource_dispatch_failed_on_postgres18",
    "trigger_workspace_datasource_sync_on_postgres18",
]
