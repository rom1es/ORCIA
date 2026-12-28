"""SQLAlchemy 2.1 Asyncio (`asyncpg`) Repository for Differentiated Hybrid RAG.

Implements native PostgreSQL 18 hybrid search (`pgvector halfvec(1024)` HNSW `<=>` + `tsvector`
GIN `ts_rank_cd` weighted `A/B/C/D` fused by Reciprocal Rank Fusion `RRF k=60`, `ARCH-P7`) and
bounded recursive CTE (`WITH RECURSIVE... WHERE depth <= 2`) on `tripartite_trace_edges`.
"""

from __future__ import annotations

from collections.abc import Iterable
from collections.abc import Set as AbstractSet

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncSession, async_sessionmaker

from orcia_core.rag._internal.sql_hybrid_search_helpers import (
    execute_lexical_only_bm25_search,
    execute_tripartite_traversal,
    format_halfvec_literal,
    rows_to_hybrid_hits,
)
from orcia_core.rag._internal.sql_rag_writes import upsert_kb_document_bundle_pg
from orcia_core.rag._internal.sql_state_queries import (
    query_kb_documents_pg,
    query_kb_stale_alerts_pg,
    query_tripartite_edges_pg,
)
from orcia_core.rag._internal.sql_tripartite_writes import (
    upsert_kb_stale_alert_pg,
    upsert_tripartite_edges_pg,
)
from orcia_core.rag.models import (
    CodeGraphEdgeEntity,
    HybridRagHit,
    KbChunkEntity,
    KbDocumentEntity,
    KbStaleAlertEntity,
    TripartiteTraceEdgeEntity,
)

_SQL_HYBRID_RRF_SEARCH = sa.text(
    """
    WITH vector_candidates AS (
        SELECT
            c.id,
            ROW_NUMBER() OVER (
                ORDER BY (c.embedding <=> CAST(:vec_literal AS halfvec(1024))) ASC,
                c.chunk_key ASC
            ) AS vector_rank
        FROM kb_chunks c
        WHERE c.workspace_id = CAST(:workspace_id AS uuid)
          AND c.chunk_role != 'PARENT'
          AND c.embedding IS NOT NULL
          AND (
              CAST(:active_model_id AS text) IS NULL
              OR c.embedding_model_id = CAST(:active_model_id AS uuid)
          )
          AND (
              CAST(:allowed_aliases AS text[]) IS NULL
              OR c.datasource_alias = ANY(CAST(:allowed_aliases AS text[]))
          )
        ORDER BY (c.embedding <=> CAST(:vec_literal AS halfvec(1024))) ASC,
                 c.chunk_key ASC
        LIMIT :candidate_limit
    ),
    lexical_candidates AS (
        SELECT
            c.id,
            ROW_NUMBER() OVER (
                ORDER BY ts_rank_cd(
                    '{0.1, 0.2, 0.4, 1.0}',
                    c.search_tsv,
                    websearch_to_tsquery('simple', :query_text)
                ) DESC,
                c.chunk_key ASC
            ) AS bm25_rank
        FROM kb_chunks c
        WHERE c.workspace_id = CAST(:workspace_id AS uuid)
          AND c.chunk_role != 'PARENT'
          AND (
              CAST(:active_model_id AS text) IS NULL
              OR c.embedding_model_id IS NULL
              OR c.embedding_model_id = CAST(:active_model_id AS uuid)
          )
          AND (
              CAST(:allowed_aliases AS text[]) IS NULL
              OR c.datasource_alias = ANY(CAST(:allowed_aliases AS text[]))
          )
          AND NULLIF(BTRIM(:query_text), '') IS NOT NULL
          AND c.search_tsv @@ websearch_to_tsquery('simple', :query_text)
        ORDER BY ts_rank_cd(
            '{0.1, 0.2, 0.4, 1.0}',
            c.search_tsv,
            websearch_to_tsquery('simple', :query_text)
        ) DESC,
        c.chunk_key ASC
        LIMIT :candidate_limit
    ),
    fused AS (
        SELECT
            COALESCE(v.id, l.id) AS chunk_id,
            COALESCE(v.vector_rank, 0)::int AS vector_rank,
            COALESCE(l.bm25_rank, 0)::int AS bm25_rank,
            ROUND(
                (
                    (
                        CASE
                            WHEN v.vector_rank IS NOT NULL
                            THEN 1.0 / (:rrf_k + v.vector_rank)
                            ELSE 0.0
                        END
                    )
                    + (
                        CASE
                            WHEN l.bm25_rank IS NOT NULL
                            THEN 1.0 / (:rrf_k + l.bm25_rank)
                            ELSE 0.0
                        END
                    )
                )::numeric,
                6
            )::float8 AS rrf_score
        FROM vector_candidates v
        FULL OUTER JOIN lexical_candidates l ON l.id = v.id
    )
    SELECT
        c.chunk_key,
        COALESCE(p.chunk_key, c.chunk_key) AS parent_chunk_key,
        d.doc_key AS document_key,
        c.datasource_alias,
        d.source_uri,
        d.revision_tag,
        c.contextual_header,
        COALESCE(p.content_text, c.content_text) AS injected_content,
        d.is_stale,
        COALESCE(ds.role, 'ACTIVE') AS datasource_role,
        f.vector_rank,
        f.bm25_rank,
        f.rrf_score
    FROM fused f
    JOIN kb_chunks c ON c.id = f.chunk_id
    JOIN kb_documents d ON d.id = c.document_id
    LEFT JOIN workspace_datasources ds ON ds.id = d.datasource_id
    LEFT JOIN kb_chunks p ON p.id = c.parent_chunk_id
    WHERE (
        CAST(:allowed_aliases AS text[]) IS NULL
        OR c.datasource_alias = ANY(CAST(:allowed_aliases AS text[]))
    )
    ORDER BY f.rrf_score DESC, c.chunk_key ASC
    LIMIT :limit;
    """
).bindparams(sa.bindparam("allowed_aliases", type_=sa.ARRAY(sa.Text())))


def _normalize_allowed_aliases(
    allowed_datasource_aliases: AbstractSet[str] | Iterable[str] | None,
) -> tuple[bool, list[str] | None]:
    """Return `(fail_closed_empty, sql_aliases)` for SQL `ANY(:allowed_aliases)` binding."""
    if allowed_datasource_aliases is None:
        return False, None
    clean = sorted({a.strip() for a in allowed_datasource_aliases if a and a.strip()})
    if not clean:
        return True, None
    return False, clean


class SqlHybridRagRepository:
    """Async SQLAlchemy 2.1 repository executing `halfvec(1024)` + `ts_rank_cd` RRF (`k=60`)."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    @staticmethod
    def format_halfvec_literal(embedding: tuple[float, ...], dim: int = 1024) -> str:
        """Format a float vector as a `pgvector` `halfvec(dim)` literal string."""
        return format_halfvec_literal(embedding, dim=dim)

    async def search_hybrid_rrf(
        self,
        *,
        workspace_id: str,
        query_text: str,
        query_embedding: tuple[float, ...] | None = None,
        embedding_model_id: str | None = None,
        allowed_datasource_aliases: AbstractSet[str] | Iterable[str] | None = None,
        rrf_k: int = 60,
        limit: int = 5,
        conn: AsyncConnection | None = None,
    ) -> tuple[HybridRagHit, ...]:
        """Execute SQL hybrid search (`halfvec(1024)` + `ts_rank_cd`) with pre-LIMIT ACL filter."""
        fail_closed, sql_aliases = _normalize_allowed_aliases(allowed_datasource_aliases)
        if fail_closed:
            return ()
        bind = getattr(self._session_factory, "kw", {}).get("bind")
        if query_embedding is None:
            if conn is not None:
                return await execute_lexical_only_bm25_search(
                    conn,
                    workspace_id=workspace_id,
                    query_text=query_text,
                    allowed_datasource_aliases=sql_aliases,
                    rrf_k=rrf_k,
                    limit=limit,
                )
            if isinstance(bind, AsyncEngine):
                async with bind.connect() as local_conn:
                    return await execute_lexical_only_bm25_search(
                        local_conn,
                        workspace_id=workspace_id,
                        query_text=query_text,
                        allowed_datasource_aliases=sql_aliases,
                        rrf_k=rrf_k,
                        limit=limit,
                    )
            async with self._session_factory() as session:
                return await execute_lexical_only_bm25_search(
                    session,
                    workspace_id=workspace_id,
                    query_text=query_text,
                    allowed_datasource_aliases=sql_aliases,
                    rrf_k=rrf_k,
                    limit=limit,
                )
        vec_literal = self.format_halfvec_literal(query_embedding, dim=1024)
        clean_model_id = (
            embedding_model_id.strip() or None if isinstance(embedding_model_id, str) else None
        )
        hybrid_params = {
            "workspace_id": workspace_id,
            "query_text": query_text,
            "vec_literal": vec_literal,
            "active_model_id": clean_model_id,
            "allowed_aliases": sql_aliases,
            "rrf_k": rrf_k,
            "limit": limit,
            "candidate_limit": max(limit * 4, 50),
        }
        if conn is not None:
            rows = (await conn.execute(_SQL_HYBRID_RRF_SEARCH, hybrid_params)).mappings().all()
            return rows_to_hybrid_hits(rows)
        if isinstance(bind, AsyncEngine):
            async with bind.connect() as local_conn:
                rows = (
                    (await local_conn.execute(_SQL_HYBRID_RRF_SEARCH, hybrid_params))
                    .mappings()
                    .all()
                )
                return rows_to_hybrid_hits(rows)
        async with self._session_factory() as session:
            rows = (await session.execute(_SQL_HYBRID_RRF_SEARCH, hybrid_params)).mappings().all()
            return rows_to_hybrid_hits(rows)

    async def traverse_tripartite_neighborhood(
        self,
        *,
        workspace_id: str,
        seed_uri: str,
        max_depth: int = 2,
    ) -> tuple[TripartiteTraceEdgeEntity, ...]:
        """Traverse `tripartite_trace_edges` with a bounded recursive CTE (`depth <= 2`, `AD-8`)."""
        async with self._session_factory() as session:
            return await execute_tripartite_traversal(
                session, workspace_id=workspace_id, seed_uri=seed_uri, max_depth=max_depth
            )

    async def list_documents_pg(
        self, *, workspace_id: str | None = None, limit: int = 200
    ) -> tuple[KbDocumentEntity, ...]:
        """List persisted `kb_documents` from PostgreSQL 18."""
        return await query_kb_documents_pg(
            self._session_factory, workspace_id=workspace_id, limit=limit
        )

    async def list_tripartite_edges_pg(
        self, *, workspace_id: str | None = None, limit: int = 200
    ) -> tuple[TripartiteTraceEdgeEntity, ...]:
        """List persisted `tripartite_trace_edges` from PostgreSQL 18."""
        return await query_tripartite_edges_pg(
            self._session_factory, workspace_id=workspace_id, limit=limit
        )

    async def list_stale_alerts_pg(
        self, *, workspace_id: str | None = None, limit: int = 200
    ) -> tuple[KbStaleAlertEntity, ...]:
        """List persisted `kb_stale_alerts` from PostgreSQL 18."""
        return await query_kb_stale_alerts_pg(
            self._session_factory, workspace_id=workspace_id, limit=limit
        )

    async def upsert_document_bundle_pg(
        self,
        *,
        document: KbDocumentEntity,
        chunks: tuple[KbChunkEntity, ...] = (),
        code_edges: tuple[CodeGraphEdgeEntity, ...] = (),
        embedding_model_id: str | None = None,
    ) -> KbDocumentEntity | None:
        """Persist `kb_documents`, `kb_chunks` (AD-24.7), and `code_graph_edges` in PG18."""
        return await upsert_kb_document_bundle_pg(
            self._session_factory,
            document=document,
            chunks=chunks,
            code_edges=code_edges,
            embedding_model_id=embedding_model_id,
        )

    async def upsert_tripartite_edges_pg(
        self, *, edges: tuple[TripartiteTraceEdgeEntity, ...]
    ) -> tuple[TripartiteTraceEdgeEntity, ...]:
        """Persist `tripartite_trace_edges` in PostgreSQL 18."""
        return await upsert_tripartite_edges_pg(self._session_factory, edges=edges)

    async def upsert_stale_alert_pg(
        self, *, alert: KbStaleAlertEntity
    ) -> KbStaleAlertEntity | None:
        """Persist a `kb_stale_alerts` entry in PostgreSQL 18."""
        return await upsert_kb_stale_alert_pg(self._session_factory, alert=alert)


__all__ = ["SqlHybridRagRepository"]
