"""Codegraph Backend Providers (`GitNexusMcpHttpProvider` & `SourcegraphScipMcpProvider`).

Implements interchangeable backend providers for normalized read-only Code Graph MCP operations.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

import httpx

from orcia_connectors.codegraph.models import (
    BlastRadiusRiskLevel,
    CallDirectionType,
    CallGraphResult,
    CodeSpanResult,
    ImpactReport,
    ReferenceLocationList,
    SymbolLocationResult,
    compute_drift_warning,
    validate_read_span_params,
)
from orcia_connectors.codegraph.pg_ast_provider import PgAstFallbackCodegraphProvider
from orcia_connectors.codegraph.sourcegraph_provider import (
    DEFAULT_SOURCEGRAPH_ENDPOINT,
    SourcegraphScipMcpProvider,
)
from orcia_core.observability.logging import get_logger

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncEngine

logger = get_logger("orcia.connectors.codegraph.providers")

DEFAULT_GITNEXUS_ENDPOINT = "http://gitnexus-mcp:8095/mcp"


def _scrub_token(text: str, token: str) -> str:
    return text.replace(token, "[REDACTED]") if token and token in text else text


def _extract_rpc_result(data: Any, token: str) -> dict[str, Any]:
    if not isinstance(data, dict):
        return {"error": "Invalid MCP JSON response", "status": "unavailable"}
    if data.get("error"):
        return {"error": _scrub_token(str(data.get("error")), token), "status": "unavailable"}
    result = data.get("result")
    if result is None:
        return {"error": "Empty MCP result", "status": "unavailable"}
    if isinstance(result, dict):
        if (
            result.get("isError") is True
            or result.get("status") == "unavailable"
            or result.get("ok") is False
            or bool(result.get("error"))
        ):
            raw_err = (
                result.get("error")
                or result.get("detail")
                or result.get("message")
                or "GitNexus tool call unavailable"
            )
            return {"error": _scrub_token(str(raw_err), token), "status": "unavailable"}
        return result
    return {"content": result}


@runtime_checkable
class CodegraphBackendProvider(Protocol):
    """Protocol for interchangeable Code Graph MCP providers."""

    provider_name: str

    async def provider_healthcheck(self) -> dict[str, Any]: ...

    async def locate_symbol(
        self,
        *,
        repo_alias: str,
        query: str,
        kind: str | None = None,
    ) -> SymbolLocationResult: ...

    async def get_call_hierarchy(
        self,
        *,
        repo_alias: str,
        symbol: str,
        file_path: str,
        direction: CallDirectionType = "both",
    ) -> CallGraphResult: ...

    async def find_references(
        self,
        *,
        repo_alias: str,
        symbol: str,
    ) -> ReferenceLocationList: ...

    async def calculate_blast_radius(
        self,
        *,
        repo_alias: str,
        modified_files: list[str],
        run_lock_commit_sha: str | None = None,
    ) -> ImpactReport: ...

    async def read_span(
        self,
        *,
        repo_alias: str,
        file_path: str,
        start_line: int,
        end_line: int,
    ) -> CodeSpanResult: ...


class GitNexusMcpHttpProvider:
    """Default provider routing 5 normalized tools to GitNexus MCP endpoint."""

    provider_name: str = "gitnexus"

    def __init__(
        self,
        *,
        endpoint: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        internal_token: str | None = None,
    ) -> None:
        self.endpoint = endpoint or os.environ.get(
            "CODEGRAPH_MCP_ENDPOINT", DEFAULT_GITNEXUS_ENDPOINT
        )
        self._http_client = http_client
        self._internal_token = (
            internal_token
            or os.environ.get("ORCIA_CODEGRAPH_INTERNAL_TOKEN")
            or os.environ.get("CODEGRAPH_INTERNAL_TOKEN")
            or "orcia-internal-codegraph-key"
        )

    def _get_headers(self) -> dict[str, str]:
        # Never log the token value
        return {
            "Content-Type": "application/json",
            "X-Orcia-Internal-Token": self._internal_token,
        }

    async def _post_tool_call(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }
        client = self._http_client
        should_close = False
        if client is None:
            client = httpx.AsyncClient(timeout=10.0)
            should_close = True
        try:
            resp = await client.post(
                self.endpoint,
                json=payload,
                headers=self._get_headers(),
                timeout=10.0,
            )
            resp.raise_for_status()
            return _extract_rpc_result(resp.json(), self._internal_token)
        except (httpx.HTTPError, ValueError) as exc:
            safe_err = _scrub_token(str(exc), self._internal_token)
            logger.warning(
                "GitNexus MCP HTTP call failed",
                extra={"tool_name": tool_name, "endpoint": self.endpoint, "error": safe_err},
            )
            return {"error": safe_err, "status": "unavailable"}
        finally:
            if should_close:
                await client.aclose()

    async def provider_healthcheck(self) -> dict[str, Any]:
        res = await self._post_tool_call("healthcheck", {})
        is_unavail = (
            res.get("status") == "unavailable" or res.get("ok") is False or bool(res.get("error"))
        )
        err = (
            _scrub_token(str(res.get("error")), self._internal_token)
            if is_unavail and res.get("error")
            else None
        )
        return {
            "provider": self.provider_name,
            "ok": not is_unavail,
            "status": "unavailable" if is_unavail else "ok",
            "endpoint": self.endpoint,
            "error": err,
        }

    async def locate_symbol(
        self, *, repo_alias: str, query: str, kind: str | None = None
    ) -> SymbolLocationResult:
        raw = await self._post_tool_call(
            "codegraph_locate_symbol", {"repo_alias": repo_alias, "query": query, "kind": kind}
        )
        if raw.get("status") == "unavailable":
            return SymbolLocationResult(
                repo_alias=repo_alias,
                query=query,
                kind=kind,
                status="unavailable",
                error=raw.get("error"),
            )
        return SymbolLocationResult(
            repo_alias=repo_alias,
            query=query,
            kind=kind,
            symbols=raw.get("symbols") or [],
            indexed_commit_sha=raw.get("indexed_commit_sha") or "HEAD",
            status="ok",
        )

    async def get_call_hierarchy(
        self, *, repo_alias: str, symbol: str, file_path: str, direction: CallDirectionType = "both"
    ) -> CallGraphResult:
        raw = await self._post_tool_call(
            "codegraph_get_call_hierarchy",
            {
                "repo_alias": repo_alias,
                "symbol": symbol,
                "file_path": file_path,
                "direction": direction,
            },
        )
        if raw.get("status") == "unavailable":
            return CallGraphResult(
                repo_alias=repo_alias,
                symbol=symbol,
                file_path=file_path,
                direction=direction,
                status="unavailable",
                error=raw.get("error"),
            )
        return CallGraphResult(
            repo_alias=repo_alias,
            symbol=symbol,
            file_path=file_path,
            direction=direction,
            nodes=raw.get("nodes") or [],
            indexed_commit_sha=raw.get("indexed_commit_sha") or "HEAD",
            status="ok",
        )

    async def find_references(self, *, repo_alias: str, symbol: str) -> ReferenceLocationList:
        raw = await self._post_tool_call(
            "codegraph_find_references", {"repo_alias": repo_alias, "symbol": symbol}
        )
        if raw.get("status") == "unavailable":
            return ReferenceLocationList(
                repo_alias=repo_alias, symbol=symbol, status="unavailable", error=raw.get("error")
            )
        return ReferenceLocationList(
            repo_alias=repo_alias,
            symbol=symbol,
            references=raw.get("references") or [],
            indexed_commit_sha=raw.get("indexed_commit_sha") or "HEAD",
            status="ok",
        )

    async def calculate_blast_radius(
        self, *, repo_alias: str, modified_files: list[str], run_lock_commit_sha: str | None = None
    ) -> ImpactReport:
        raw = await self._post_tool_call(
            "codegraph_calculate_blast_radius",
            {
                "repo_alias": repo_alias,
                "modified_files": modified_files,
                "run_lock_commit_sha": run_lock_commit_sha,
            },
        )
        if raw.get("status") == "unavailable":
            return ImpactReport(
                repo_alias=repo_alias,
                modified_files=modified_files,
                run_lock_commit_sha=run_lock_commit_sha,
                status="unavailable",
                error=raw.get("error"),
            )
        indexed_sha = raw.get("indexed_commit_sha") or "HEAD"
        drift = compute_drift_warning(
            indexed_commit_sha=indexed_sha, run_lock_commit_sha=run_lock_commit_sha
        )
        raw_score = raw.get("blast_radius_score")
        try:
            score = float(0.1 * len(modified_files) if raw_score is None else raw_score)
        except (TypeError, ValueError):
            score = 0.1 * len(modified_files)
        risk: BlastRadiusRiskLevel = "HIGH" if score > 5.0 else ("MEDIUM" if score > 1.0 else "LOW")
        raw_risk = raw.get("risk_level")
        valid_risk: BlastRadiusRiskLevel = (
            raw_risk if raw_risk in ("LOW", "MEDIUM", "HIGH", "CRITICAL") else risk
        )
        return ImpactReport(
            repo_alias=repo_alias,
            modified_files=modified_files,
            run_lock_commit_sha=run_lock_commit_sha,
            indexed_commit_sha=indexed_sha,
            impacted_files=raw.get("impacted_files") or list(modified_files),
            impacted_symbols=raw.get("impacted_symbols") or [],
            blast_radius_score=score,
            risk_level=valid_risk,
            drift_warning=drift,
            status="ok",
        )

    async def read_span(
        self, *, repo_alias: str, file_path: str, start_line: int, end_line: int
    ) -> CodeSpanResult:
        validate_read_span_params(file_path, start_line, end_line)
        raw = await self._post_tool_call(
            "codegraph_read_span",
            {
                "repo_alias": repo_alias,
                "file_path": file_path,
                "start_line": start_line,
                "end_line": end_line,
            },
        )
        if raw.get("status") == "unavailable":
            return CodeSpanResult(
                repo_alias=repo_alias,
                file_path=file_path,
                start_line=start_line,
                end_line=end_line,
                total_lines=0,
                content="",
                status="unavailable",
                error=raw.get("error"),
            )
        raw_content = raw.get("content")
        content = raw_content if isinstance(raw_content, str) else ""
        return CodeSpanResult(
            repo_alias=repo_alias,
            file_path=file_path,
            start_line=start_line,
            end_line=end_line,
            total_lines=len(content.splitlines()) if content else 0,
            content=content,
            indexed_commit_sha=raw.get("indexed_commit_sha") or "HEAD",
            status="ok",
        )


def build_codegraph_provider(
    provider_name: str | None = None,
    *,
    http_client: httpx.AsyncClient | None = None,
    engine: AsyncEngine | None = None,
    workspace_id: str | None = None,
    datasource_id: str | None = None,
) -> CodegraphBackendProvider:
    """Build the configured CodegraphBackendProvider instance."""
    name = (provider_name or os.environ.get("CODEGRAPH_PROVIDER", "gitnexus")).strip().lower()
    if name in ("sourcegraph", "sourcegraph_scip", "scip"):
        return SourcegraphScipMcpProvider(http_client=http_client)
    if name in ("pg_ast", "pg-ast", "postgres_ast", "pg18_ast"):
        return PgAstFallbackCodegraphProvider(
            engine=engine, workspace_id=workspace_id, datasource_id=datasource_id
        )
    return GitNexusMcpHttpProvider(http_client=http_client)


__all__ = [
    "DEFAULT_GITNEXUS_ENDPOINT",
    "DEFAULT_SOURCEGRAPH_ENDPOINT",
    "CodegraphBackendProvider",
    "GitNexusMcpHttpProvider",
    "PgAstFallbackCodegraphProvider",
    "SourcegraphScipMcpProvider",
    "build_codegraph_provider",
]
