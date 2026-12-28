"""Private PG18 SQL query helpers for `PgAstFallbackCodegraphProvider`."""

from __future__ import annotations

from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection

from orcia_connectors.codegraph._pg_ast_helpers import (
    _extract_symbol_name,
    _infer_symbol_kind,
    escape_ilike,
    parse_uuid,
    resolve_repo_scope,
    run_scoped_query,
)
from orcia_connectors.codegraph.models import (
    BlastRadiusRiskLevel,
    CallDirectionType,
    CallGraphResult,
    CallHierarchyNode,
    CodeSpanResult,
    ImpactReport,
    ReferenceLocation,
    ReferenceLocationList,
    SymbolLocation,
    SymbolLocationResult,
    compute_drift_warning,
)

__all__ = [
    "_extract_symbol_name",
    "_infer_symbol_kind",
    "escape_ilike",
    "parse_uuid",
    "query_blast_radius",
    "query_call_hierarchy",
    "query_find_references",
    "query_locate_symbol",
    "query_read_span",
    "resolve_repo_scope",
    "run_scoped_query",
]


async def _fetch_ast_rows(
    conn: AsyncConnection, wid: str, ds_id: str, pat: str, limit: int = 50
) -> list[Any]:
    sql = (
        "SELECT d.title, c.contextual_header, c.content_text "
        "FROM kb_chunks c JOIN kb_documents d ON d.id = c.document_id "
        "WHERE d.workspace_id = CAST(:wid AS uuid) AND d.datasource_id = CAST(:ds_id AS uuid) "
        "AND c.workspace_id = CAST(:wid AS uuid) AND c.chunk_role = 'AST_SYMBOL' "
        "AND (c.contextual_header ILIKE :pat ESCAPE '\\' OR c.content_text ILIKE :pat ESCAPE '\\') "
        "ORDER BY d.title ASC, c.id ASC LIMIT :lim"
    )
    res = await conn.execute(sa.text(sql), {"wid": wid, "ds_id": ds_id, "pat": pat, "lim": limit})
    return list(res.fetchall())


async def _fetch_edges(
    conn: AsyncConnection, wid: str, repo_uri: str, col: str, where: str, params: dict[str, Any]
) -> set[str]:
    sql = (
        f"SELECT DISTINCT {col} FROM code_graph_edges "
        f"WHERE workspace_id = CAST(:wid AS uuid) AND source_repo_uri = :repo_uri "
        f"AND {where} ORDER BY {col} ASC LIMIT 50"
    )
    rows = (
        await conn.execute(sa.text(sql), {"wid": wid, "repo_uri": repo_uri, **params})
    ).fetchall()
    return {str(r[0]) for r in rows if r[0]}


async def query_locate_symbol(
    conn: AsyncConnection,
    scope: tuple[str, str, str, str | None],
    repo_alias: str,
    query: str,
    kind: str | None,
) -> SymbolLocationResult:
    wid, ds_id, _uri, head_sha = scope
    cleaned_q = query.strip()
    if not cleaned_q:
        return SymbolLocationResult(
            repo_alias=repo_alias, query=query, kind=kind, indexed_commit_sha=head_sha, status="ok"
        )
    rows = await _fetch_ast_rows(conn, wid, ds_id, f"%{escape_ilike(cleaned_q)}%")
    norm_kind = kind.strip().lower() if kind and kind.strip() else None
    symbols: list[SymbolLocation] = []
    for fp_raw, hdr_raw, txt_raw in rows:
        fp, hdr, txt = str(fp_raw or ""), str(hdr_raw or ""), str(txt_raw or "")
        inferred = _infer_symbol_kind(txt)
        if norm_kind and inferred != norm_kind:
            continue
        loc = SymbolLocation(
            file_path=fp,
            start_line=1,
            end_line=max(1, len(txt.splitlines())),
            symbol_name=_extract_symbol_name(hdr, fp),
            kind=inferred,
        )
        symbols.append(loc)
        if len(symbols) >= 25:
            break
    return SymbolLocationResult(
        repo_alias=repo_alias,
        query=query,
        kind=kind,
        symbols=symbols,
        indexed_commit_sha=head_sha,
        status="ok",
    )


async def query_call_hierarchy(
    conn: AsyncConnection,
    scope: tuple[str, str, str, str | None],
    repo_alias: str,
    symbol: str,
    file_path: str,
    direction: CallDirectionType,
) -> CallGraphResult:
    wid, _ds_id, repo_uri, head_sha = scope
    sym = symbol.strip()
    if not sym:
        return CallGraphResult(
            repo_alias=repo_alias,
            symbol=symbol,
            file_path=file_path,
            direction=direction,
            indexed_commit_sha=head_sha,
            status="ok",
        )
    pat = f"%{escape_ilike(sym)}%"
    callers: list[str] = []
    if direction in ("callers", "both"):
        c_where = (
            "edge_type IN ('CALLS', 'TESTED_BY') "
            "AND (target_symbol = :sym OR target_symbol ILIKE :pat ESCAPE '\\')"
        )
        callers = sorted(
            await _fetch_edges(
                conn, wid, repo_uri, "source_symbol", c_where, {"sym": sym, "pat": pat}
            )
        )
    callees: list[str] = []
    if direction in ("callees", "both"):
        e_where = (
            "edge_type IN ('CALLS', 'TESTED_BY') "
            "AND (source_symbol = :sym OR source_symbol ILIKE :pat ESCAPE '\\')"
        )
        callees = sorted(
            await _fetch_edges(
                conn, wid, repo_uri, "target_symbol", e_where, {"sym": sym, "pat": pat}
            )
        )
    nodes = (
        [
            CallHierarchyNode(
                symbol=symbol, file_path=file_path, line=1, callers=callers, callees=callees
            )
        ]
        if (callers or callees)
        else []
    )
    return CallGraphResult(
        repo_alias=repo_alias,
        symbol=symbol,
        file_path=file_path,
        direction=direction,
        nodes=nodes,
        indexed_commit_sha=head_sha,
        status="ok",
    )


async def query_find_references(
    conn: AsyncConnection, scope: tuple[str, str, str, str | None], repo_alias: str, symbol: str
) -> ReferenceLocationList:
    wid, ds_id, repo_uri, head_sha = scope
    sym = symbol.strip()
    if not sym:
        return ReferenceLocationList(
            repo_alias=repo_alias, symbol=symbol, indexed_commit_sha=head_sha, status="ok"
        )
    chunk_rows = await _fetch_ast_rows(conn, wid, ds_id, f"%{escape_ilike(sym)}%")
    edge_rows: list[Any] = []
    if repo_uri:
        sql = (
            "SELECT DISTINCT source_symbol, edge_type FROM code_graph_edges "
            "WHERE workspace_id = CAST(:wid AS uuid) AND source_repo_uri = :repo_uri "
            "AND target_symbol = :sym AND edge_type = 'IMPORTS' ORDER BY source_symbol ASC LIMIT 50"
        )
        edge_rows = list(
            (
                await conn.execute(sa.text(sql), {"wid": wid, "repo_uri": repo_uri, "sym": sym})
            ).fetchall()
        )
    refs: list[ReferenceLocation] = []
    seen_files: set[str] = set()
    sym_lower = sym.lower()
    for fp_raw, _hdr, txt_raw in chunk_rows:
        fp = str(fp_raw or "")
        seen_files.add(fp)
        for idx, line_txt in enumerate(str(txt_raw or "").splitlines(), start=1):
            if sym_lower in line_txt.lower():
                refs.append(
                    ReferenceLocation(
                        file_path=fp, line=idx, context_snippet=line_txt.strip()[:200]
                    )
                )
                if len(refs) >= 50:
                    break
        if len(refs) >= 50:
            break
    for src_sym, edge_type in edge_rows:
        src = str(src_sym or "")
        if src not in seen_files and len(refs) < 50:
            refs.append(
                ReferenceLocation(
                    file_path=src, line=1, context_snippet=f"{edge_type}: {src} -> {symbol}"
                )
            )
    return ReferenceLocationList(
        repo_alias=repo_alias,
        symbol=symbol,
        references=refs,
        indexed_commit_sha=head_sha,
        status="ok",
    )


async def query_blast_radius(
    conn: AsyncConnection,
    scope: tuple[str, str, str, str | None],
    repo_alias: str,
    modified_files: list[str],
    run_lock_commit_sha: str | None,
) -> ImpactReport:
    wid, _ds_id, repo_uri, head_sha = scope
    mod_list = [f.strip() for f in modified_files if f and f.strip()]
    defined_syms: set[str] = set()
    if mod_list:
        defined_syms = await _fetch_edges(
            conn,
            wid,
            repo_uri,
            "target_symbol",
            "edge_type = 'DEFINES' AND source_symbol = ANY(:files)",
            {"files": mod_list},
        )
    targets = sorted(defined_syms | set(mod_list))
    caller_syms: set[str] = set()
    if targets:
        caller_syms = await _fetch_edges(
            conn,
            wid,
            repo_uri,
            "source_symbol",
            "edge_type IN ('CALLS', 'IMPORTS', 'TESTED_BY') AND target_symbol = ANY(:targets)",
            {"targets": targets},
        )
    caller_files: set[str] = set()
    if caller_syms:
        caller_files = await _fetch_edges(
            conn,
            wid,
            repo_uri,
            "source_symbol",
            "edge_type = 'DEFINES' AND target_symbol = ANY(:callers)",
            {"callers": sorted(caller_syms)},
        )
    impacted_files = sorted(set(mod_list) | caller_files)
    impacted_symbols = sorted(defined_syms | caller_syms)
    score = (
        round(min(10.0, 0.5 * len(impacted_files) + 0.25 * len(impacted_symbols)), 2)
        if (impacted_files or impacted_symbols)
        else 0.0
    )
    risk: BlastRadiusRiskLevel = "HIGH" if score > 5.0 else ("MEDIUM" if score > 1.0 else "LOW")
    drift = compute_drift_warning(
        indexed_commit_sha=head_sha, run_lock_commit_sha=run_lock_commit_sha
    )
    return ImpactReport(
        repo_alias=repo_alias,
        modified_files=modified_files,
        run_lock_commit_sha=run_lock_commit_sha,
        indexed_commit_sha=head_sha,
        impacted_files=impacted_files,
        impacted_symbols=impacted_symbols,
        blast_radius_score=score,
        risk_level=risk,
        drift_warning=drift,
        status="ok",
    )


async def query_read_span(
    conn: AsyncConnection,
    scope: tuple[str, str, str, str | None],
    repo_alias: str,
    file_path: str,
    start_line: int,
    end_line: int,
) -> CodeSpanResult:
    wid, ds_id, _uri, head_sha = scope
    sql = (
        "SELECT c.chunk_role, c.contextual_header, c.content_text "
        "FROM kb_chunks c JOIN kb_documents d ON d.id = c.document_id "
        "WHERE d.workspace_id = CAST(:wid AS uuid) AND d.datasource_id = CAST(:ds_id AS uuid) "
        "AND c.workspace_id = CAST(:wid AS uuid) AND d.title = :file_path ORDER BY c.id ASC"
    )
    rows = (
        await conn.execute(
            sa.text(sql), {"wid": wid, "ds_id": ds_id, "file_path": file_path.strip()}
        )
    ).fetchall()
    if not rows:
        return CodeSpanResult(
            repo_alias=repo_alias,
            file_path=file_path,
            start_line=start_line,
            end_line=end_line,
            total_lines=0,
            content="",
            indexed_commit_sha=head_sha,
            status="unavailable",
            error=f"File {file_path!r} not indexed in repo {repo_alias!r}",
        )
    parent_texts = [str(r[2]) for r in rows if r[0] == "PARENT" and r[2]]
    if parent_texts:
        texts = parent_texts
    else:
        seen_classes: set[str] = set()
        texts = []
        for _role, hdr, content in rows:
            txt = str(content or "")
            if not txt:
                continue
            sym_name = _extract_symbol_name(str(hdr or ""), file_path)
            if "." in sym_name and sym_name.split(".", 1)[0] in seen_classes:
                continue
            if "." not in sym_name and txt.lstrip().startswith("class "):
                seen_classes.add(sym_name)
            texts.append(txt)
    all_lines = "\n".join(texts).splitlines()
    sliced = all_lines[start_line - 1 : end_line]
    return CodeSpanResult(
        repo_alias=repo_alias,
        file_path=file_path,
        start_line=start_line,
        end_line=end_line,
        total_lines=len(sliced),
        content="\n".join(sliced),
        indexed_commit_sha=head_sha,
        status="ok",
    )
