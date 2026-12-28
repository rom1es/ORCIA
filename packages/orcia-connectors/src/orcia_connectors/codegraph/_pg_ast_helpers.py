"""Private scope, escaping, and symbol-parsing helpers for `PgAstFallbackCodegraphProvider`."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from orcia_core.observability.logging import get_logger

logger = get_logger("orcia.connectors.codegraph.pg_ast")


def escape_ilike(value: str) -> str:
    """Escape SQL LIKE/ILIKE metacharacters using backslash escape."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def parse_uuid(raw: str | None) -> str | None:
    if not raw or not str(raw).strip():
        return None
    try:
        return str(UUID(str(raw).strip()))
    except (ValueError, TypeError):
        return None


def _extract_symbol_name(contextual_header: str, file_path: str) -> str:
    if "> " in contextual_header:
        name = contextual_header.split("> ", 1)[1].split(" |", 1)[0].strip()
        if name:
            return name
    return file_path


def _infer_symbol_kind(content_text: str) -> str:
    stripped = content_text.lstrip()
    if stripped.startswith("class "):
        return "class"
    if stripped.startswith(("async def ", "def ")):
        return "function"
    return "symbol"


async def resolve_repo_scope(
    conn: AsyncConnection,
    workspace_id: str | None,
    datasource_id: str | None,
    repo_alias: str,
) -> tuple[str, str, str, str | None] | None:
    wid = parse_uuid(workspace_id)
    if wid is None or not repo_alias.strip():
        return None
    ds_id: str | None = None
    if datasource_id is not None and str(datasource_id).strip():
        ds_id = parse_uuid(datasource_id)
        if ds_id is None:
            return None
    ds_filter = "AND ds.id = CAST(:ds_id AS uuid)" if ds_id is not None else ""
    sql = (
        "SELECT ds.workspace_id::text, ds.id::text, "
        "COALESCE(NULLIF(BTRIM(ds.uri), ''), ec.base_url, '') AS repo_uri, "
        "ds.codegraph_head_sha FROM workspace_datasources ds "
        "LEFT JOIN enterprise_connectors ec ON ec.id = ds.connector_id AND ec.enabled = TRUE "
        "WHERE ds.workspace_id = CAST(:wid AS uuid) AND ds.alias = :alias "
        "AND ds.source_nature = 'SOURCE_CODE' AND ds.codegraph_enabled = TRUE "
        "AND ds.codegraph_status NOT IN ('DISABLED', 'PAUSED_REFERENT_RENEWAL_REQUIRED') "
        f"{ds_filter} LIMIT 1"
    )
    params: dict[str, Any] = {"wid": wid, "alias": repo_alias.strip()}
    if ds_id is not None:
        params["ds_id"] = ds_id
    row = (await conn.execute(sa.text(sql), params)).fetchone()
    if row is None:
        return None
    return (str(row[0]), str(row[1]), str(row[2] or ""), str(row[3]) if row[3] else None)


async def run_scoped_query[T](
    engine: AsyncEngine | None,
    workspace_id: str | None,
    datasource_id: str | None,
    repo_alias: str,
    *,
    require_repo_uri: bool = False,
    op_name: str,
    on_error: Callable[[str], T],
    fn: Callable[[AsyncConnection, tuple[str, str, str, str | None]], Awaitable[T]],
) -> T:
    """Resolve repo scope under an async connection and fail closed on error."""
    if engine is None:
        return on_error("PG18 engine not configured")
    try:
        async with engine.connect() as conn:
            scope = await resolve_repo_scope(conn, workspace_id, datasource_id, repo_alias)
            if scope is None or (require_repo_uri and not scope[2]):
                return on_error(f"Repository {repo_alias!r} not scoped")
            return await fn(conn, scope)
    except Exception as exc:  # noqa: BLE001
        logger.warning("pg_ast %s failed", op_name, extra={"error_type": type(exc).__name__})
        return on_error(f"PG18 query failed ({type(exc).__name__})")
