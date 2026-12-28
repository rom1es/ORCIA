"""PostgreSQL 18 queries and state updates for `POLLING_24H` Git remote sweeps."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

_ELIGIBLE_POLLING_PREDICATE = (
    "ds.source_nature = 'SOURCE_CODE' AND ds.sync_mode = 'POLLING_24H' "
    "AND ds.codegraph_enabled = TRUE "
    "AND ds.codegraph_status NOT IN ('DISABLED', 'INDEXING', 'PAUSED_REFERENT_RENEWAL_REQUIRED')"
)
_POLLING_CANDIDATE_SELECT = (
    "SELECT ds.id, ds.workspace_id, ds.alias, ds.target_ref, ds.uri, ds.connector_id, "
    "ec.base_url, ec.auth_mode, ds.freshness_status, ds.codegraph_enabled, "
    "ds.codegraph_auth_mode, ds.codegraph_status, ds.codegraph_head_sha, ds.last_probe_at, "
    "(ds.encrypted_ssh_private_key IS NOT NULL) "
    "FROM workspace_datasources ds LEFT JOIN enterprise_connectors ec ON ec.id = ds.connector_id"
)


@dataclass(frozen=True, slots=True)
class PollingSweepCandidate:
    """Due `POLLING_24H` `SOURCE_CODE` datasource row for remote `HEAD` probe."""

    datasource_id: str
    workspace_id: str
    alias: str
    target_ref: str | None
    uri: str
    connector_id: str | None
    connector_base_url: str | None
    connector_auth_mode: str | None
    freshness_status: str
    codegraph_enabled: bool
    codegraph_auth_mode: str
    codegraph_status: str
    codegraph_head_sha: str | None
    last_probe_at: datetime | None
    has_datasource_ssh_key: bool = False


def _row_to_candidate(r: Any) -> PollingSweepCandidate:
    return PollingSweepCandidate(
        datasource_id=str(r[0]),
        workspace_id=str(r[1]),
        alias=str(r[2]),
        target_ref=str(r[3]) if r[3] else None,
        uri=str(r[4] or ""),
        connector_id=str(r[5]) if r[5] else None,
        connector_base_url=str(r[6]) if r[6] else None,
        connector_auth_mode=str(r[7]) if r[7] else None,
        freshness_status=str(r[8] or "PENDING_INITIAL_SYNC"),
        codegraph_enabled=bool(r[9]),
        codegraph_auth_mode=str(r[10] or "SERVICE_ACCOUNT"),
        codegraph_status=str(r[11] or "DISABLED"),
        codegraph_head_sha=str(r[12]) if r[12] else None,
        last_probe_at=r[13],
        has_datasource_ssh_key=bool(r[14]),
    )


def _parse_uuid_str(raw_id: str) -> str | None:
    try:
        return str(UUID(raw_id.strip()))
    except (ValueError, AttributeError):
        return None


async def _exec_returning_id(
    conn: AsyncConnection, sql: str, *, datasource_id: str, now_utc: datetime
) -> bool:
    ds_str = _parse_uuid_str(datasource_id)
    if ds_str is None:
        return False
    res = await conn.execute(sa.text(sql), {"ds_id": ds_str, "now_utc": now_utc})
    return res.fetchone() is not None


async def list_due_polling_24h_datasources_pg18(
    engine: AsyncEngine, *, due_before: datetime, batch_limit: int = 50
) -> list[PollingSweepCandidate]:
    """List due `POLLING_24H` `SOURCE_CODE` datasources with `codegraph_enabled = TRUE`."""
    bounded = max(1, min(int(batch_limit), 500))
    async with engine.connect() as conn:
        tbl = (await conn.execute(sa.text("SELECT to_regclass('workspace_datasources')"))).scalar()
        if tbl is None:
            return []
        stmt = sa.text(
            f"{_POLLING_CANDIDATE_SELECT} WHERE {_ELIGIBLE_POLLING_PREDICATE} "
            "AND (ds.last_probe_at IS NULL OR ds.last_probe_at <= :due_before) "
            "ORDER BY ds.last_probe_at ASC NULLS FIRST, ds.id ASC LIMIT :batch_limit;"
        )
        rows = (
            await conn.execute(stmt, {"due_before": due_before, "batch_limit": bounded})
        ).fetchall()
    return [_row_to_candidate(row) for row in rows]


async def get_polling_24h_candidate_on_conn(
    conn: AsyncConnection, *, datasource_id: str, due_before: datetime
) -> PollingSweepCandidate | None:
    """Re-verify candidate eligibility on an active connection."""
    ds_str = _parse_uuid_str(datasource_id)
    if ds_str is None:
        return None
    stmt = sa.text(
        f"{_POLLING_CANDIDATE_SELECT} WHERE ds.id = CAST(:ds_id AS uuid) "
        f"AND {_ELIGIBLE_POLLING_PREDICATE} "
        "AND (ds.last_probe_at IS NULL OR ds.last_probe_at <= :due_before);"
    )
    row = (await conn.execute(stmt, {"ds_id": ds_str, "due_before": due_before})).fetchone()
    return _row_to_candidate(row) if row is not None else None


async def acquire_polling_probe_lease_on_conn(
    conn: AsyncConnection,
    *,
    datasource_id: str,
    due_before: datetime,
    lease_seconds: float = 60.0,
) -> datetime | None:
    """Atomically acquire or reclaim an expired `probe_locked_until` DB lease."""
    ds_str = _parse_uuid_str(datasource_id)
    if ds_str is None:
        return None
    bounded_lease = max(1.0, min(300.0, float(lease_seconds)))
    sql = (
        "UPDATE workspace_datasources AS ds "
        "SET probe_locked_until = NOW() + make_interval(secs => :lease_seconds) "
        f"WHERE ds.id = CAST(:ds_id AS uuid) AND {_ELIGIBLE_POLLING_PREDICATE} "
        "AND (ds.last_probe_at IS NULL OR ds.last_probe_at <= :due_before) "
        "AND (ds.probe_locked_until IS NULL OR ds.probe_locked_until <= NOW()) "
        "RETURNING ds.probe_locked_until;"
    )
    row = (
        await conn.execute(
            sa.text(sql),
            {"ds_id": ds_str, "due_before": due_before, "lease_seconds": bounded_lease},
        )
    ).fetchone()
    return row[0] if row is not None else None


async def release_polling_probe_lease_on_conn(
    conn: AsyncConnection,
    *,
    datasource_id: str,
    lease_until: datetime | None = None,
) -> bool:
    """Clear `probe_locked_until`, fenced to `lease_until` when provided."""
    ds_str = _parse_uuid_str(datasource_id)
    if ds_str is None:
        return False
    if lease_until is not None:
        stmt = sa.text(
            "UPDATE workspace_datasources AS ds SET probe_locked_until = NULL "
            "WHERE ds.id = CAST(:ds_id AS uuid) AND ds.probe_locked_until = :lease_until "
            "RETURNING ds.id;"
        )
        params: dict[str, Any] = {"ds_id": ds_str, "lease_until": lease_until}
    else:
        stmt = sa.text(
            "UPDATE workspace_datasources AS ds SET probe_locked_until = NULL "
            "WHERE ds.id = CAST(:ds_id AS uuid) RETURNING ds.id;"
        )
        params = {"ds_id": ds_str}
    res = await conn.execute(stmt, params)
    return res.fetchone() is not None


async def mark_polling_probe_unchanged_on_conn(
    conn: AsyncConnection, *, datasource_id: str, now_utc: datetime
) -> bool:
    """Update `last_probe_at` without changing `freshness_status` when remote `HEAD` matches."""
    sql = (
        "UPDATE workspace_datasources AS ds SET last_probe_at = :now_utc "
        f"WHERE ds.id = CAST(:ds_id AS uuid) AND {_ELIGIBLE_POLLING_PREDICATE} RETURNING ds.id;"
    )
    return await _exec_returning_id(conn, sql, datasource_id=datasource_id, now_utc=now_utc)


async def claim_polling_24h_reindex_on_conn(
    conn: AsyncConnection, *, datasource_id: str, now_utc: datetime
) -> bool:
    """Atomically claim a due `POLLING_24H` datasource for `codegraph_indexer` dispatch."""
    sql = (
        "UPDATE workspace_datasources AS ds SET codegraph_status = 'INDEXING', "
        "freshness_status = CASE WHEN ds.freshness_status IN ('SYNCED', 'SYNC_ERROR') "
        "THEN 'STALE' ELSE ds.freshness_status END, last_probe_at = :now_utc "
        f"WHERE ds.id = CAST(:ds_id AS uuid) AND {_ELIGIBLE_POLLING_PREDICATE} RETURNING ds.id;"
    )
    return await _exec_returning_id(conn, sql, datasource_id=datasource_id, now_utc=now_utc)


async def mark_polling_probe_auth_paused_on_conn(
    conn: AsyncConnection, *, datasource_id: str, now_utc: datetime
) -> bool:
    """Pause `POLLING_24H` codegraph indexing when credentials are missing or rejected."""
    sql = (
        "UPDATE workspace_datasources AS ds "
        "SET codegraph_status = 'PAUSED_REFERENT_RENEWAL_REQUIRED', "
        "freshness_status = 'SYNC_ERROR', last_probe_at = :now_utc "
        "WHERE ds.id = CAST(:ds_id AS uuid) AND ds.source_nature = 'SOURCE_CODE' "
        "AND ds.sync_mode = 'POLLING_24H' AND ds.codegraph_enabled = TRUE RETURNING ds.id;"
    )
    return await _exec_returning_id(conn, sql, datasource_id=datasource_id, now_utc=now_utc)


async def mark_polling_probe_error_on_conn(
    conn: AsyncConnection, *, datasource_id: str, now_utc: datetime, mark_sync_error: bool = False
) -> bool:
    """Record `last_probe_at` on probe failure and optionally mark `SYNC_ERROR`/`ERROR`."""
    set_clause = (
        "freshness_status = 'SYNC_ERROR', codegraph_status = CASE WHEN ds.codegraph_enabled "
        "AND ds.codegraph_status != 'PAUSED_REFERENT_RENEWAL_REQUIRED' THEN 'ERROR' "
        "ELSE ds.codegraph_status END, last_probe_at = :now_utc"
        if mark_sync_error
        else "last_probe_at = :now_utc"
    )
    sql = (
        f"UPDATE workspace_datasources AS ds SET {set_clause} WHERE ds.id = CAST(:ds_id AS uuid) "
        "AND ds.source_nature = 'SOURCE_CODE' AND ds.sync_mode = 'POLLING_24H' RETURNING ds.id;"
    )
    return await _exec_returning_id(conn, sql, datasource_id=datasource_id, now_utc=now_utc)


__all__ = [
    "PollingSweepCandidate",
    "acquire_polling_probe_lease_on_conn",
    "claim_polling_24h_reindex_on_conn",
    "get_polling_24h_candidate_on_conn",
    "list_due_polling_24h_datasources_pg18",
    "mark_polling_probe_auth_paused_on_conn",
    "mark_polling_probe_error_on_conn",
    "mark_polling_probe_unchanged_on_conn",
    "release_polling_probe_lease_on_conn",
]
