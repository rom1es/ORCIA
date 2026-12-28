"""PG18 AST Fallback Codegraph Provider (`PgAstFallbackCodegraphProvider`, `REQ-14`).

Queries PostgreSQL 18 `kb_documents`, `kb_chunks` (`AST_SYMBOL`), and `code_graph_edges`
strictly scoped to `(workspace_id, datasource_id/repo_alias)`.
"""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from orcia_connectors.codegraph._pg_ast_sql import (
    query_blast_radius,
    query_call_hierarchy,
    query_find_references,
    query_locate_symbol,
    query_read_span,
    run_scoped_query,
)
from orcia_connectors.codegraph.models import (
    CallDirectionType,
    CallGraphResult,
    CodeSpanResult,
    ImpactReport,
    ReferenceLocationList,
    SymbolLocationResult,
    validate_read_span_params,
)
from orcia_core.observability.logging import get_logger

logger = get_logger("orcia.connectors.codegraph.pg_ast")


class PgAstFallbackCodegraphProvider:
    """Read-only Code Graph provider backed by PG18 `kb_chunks` and `code_graph_edges`."""

    provider_name: str = "pg_ast"

    def __init__(
        self,
        *,
        engine: AsyncEngine | None = None,
        workspace_id: str | None = None,
        datasource_id: str | None = None,
    ) -> None:
        self._engine = engine
        self._workspace_id = workspace_id
        self._datasource_id = datasource_id

    async def provider_healthcheck(self) -> dict[str, Any]:
        if self._engine is None:
            return {
                "provider": self.provider_name,
                "ok": False,
                "status": "unavailable",
                "error": "PG18 engine not configured",
            }
        try:
            async with self._engine.connect() as conn:
                await conn.execute(sa.text("SELECT 1"))
            return {"provider": self.provider_name, "ok": True, "status": "ok", "error": None}
        except Exception as exc:  # noqa: BLE001
            logger.warning("pg_ast healthcheck failed", extra={"error_type": type(exc).__name__})
            return {
                "provider": self.provider_name,
                "ok": False,
                "status": "unavailable",
                "error": f"PG18 healthcheck failed ({type(exc).__name__})",
            }

    async def locate_symbol(
        self, *, repo_alias: str, query: str, kind: str | None = None
    ) -> SymbolLocationResult:
        return await run_scoped_query(
            self._engine,
            self._workspace_id,
            self._datasource_id,
            repo_alias,
            op_name="locate_symbol",
            on_error=lambda err: SymbolLocationResult(
                repo_alias=repo_alias, query=query, kind=kind, status="unavailable", error=err
            ),
            fn=lambda conn, scope: query_locate_symbol(conn, scope, repo_alias, query, kind),
        )

    async def get_call_hierarchy(
        self,
        *,
        repo_alias: str,
        symbol: str,
        file_path: str,
        direction: CallDirectionType = "both",
    ) -> CallGraphResult:
        return await run_scoped_query(
            self._engine,
            self._workspace_id,
            self._datasource_id,
            repo_alias,
            require_repo_uri=True,
            op_name="get_call_hierarchy",
            on_error=lambda err: CallGraphResult(
                repo_alias=repo_alias,
                symbol=symbol,
                file_path=file_path,
                direction=direction,
                status="unavailable",
                error=err,
            ),
            fn=lambda conn, scope: query_call_hierarchy(
                conn, scope, repo_alias, symbol, file_path, direction
            ),
        )

    async def find_references(self, *, repo_alias: str, symbol: str) -> ReferenceLocationList:
        return await run_scoped_query(
            self._engine,
            self._workspace_id,
            self._datasource_id,
            repo_alias,
            op_name="find_references",
            on_error=lambda err: ReferenceLocationList(
                repo_alias=repo_alias, symbol=symbol, status="unavailable", error=err
            ),
            fn=lambda conn, scope: query_find_references(conn, scope, repo_alias, symbol),
        )

    async def calculate_blast_radius(
        self,
        *,
        repo_alias: str,
        modified_files: list[str],
        run_lock_commit_sha: str | None = None,
    ) -> ImpactReport:
        return await run_scoped_query(
            self._engine,
            self._workspace_id,
            self._datasource_id,
            repo_alias,
            require_repo_uri=True,
            op_name="calculate_blast_radius",
            on_error=lambda err: ImpactReport(
                repo_alias=repo_alias,
                modified_files=modified_files,
                run_lock_commit_sha=run_lock_commit_sha,
                status="unavailable",
                error=err,
            ),
            fn=lambda conn, scope: query_blast_radius(
                conn, scope, repo_alias, modified_files, run_lock_commit_sha
            ),
        )

    async def read_span(
        self, *, repo_alias: str, file_path: str, start_line: int, end_line: int
    ) -> CodeSpanResult:
        validate_read_span_params(file_path, start_line, end_line)
        return await run_scoped_query(
            self._engine,
            self._workspace_id,
            self._datasource_id,
            repo_alias,
            op_name="read_span",
            on_error=lambda err: CodeSpanResult(
                repo_alias=repo_alias,
                file_path=file_path,
                start_line=start_line,
                end_line=end_line,
                total_lines=0,
                content="",
                status="unavailable",
                error=err,
            ),
            fn=lambda conn, scope: query_read_span(
                conn, scope, repo_alias, file_path, start_line, end_line
            ),
        )


__all__ = ["PgAstFallbackCodegraphProvider"]
