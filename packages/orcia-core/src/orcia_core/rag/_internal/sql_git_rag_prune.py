"""Atomic single-transaction PG18 upsert and pruning for Git repos (`REQ-06`, `REQ-07`)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.rag._internal.sql_rag_writes import _format_halfvec_literal, parse_uuid_or_none
from orcia_core.rag.models import CodeGraphEdgeEntity, KbChunkEntity, KbDocumentEntity
from orcia_core.rag.vector_and_ast import datasource_key_tag

_ALLOWED_DOC_SCHEMES = frozenset({"confluence", "jira", "git", "db"})


@dataclass(frozen=True, slots=True)
class GitDocumentBundle:
    """One indexed Git document with its chunks and code-graph edges."""

    document: KbDocumentEntity
    chunks: tuple[KbChunkEntity, ...] = ()
    code_edges: tuple[CodeGraphEdgeEntity, ...] = ()


@dataclass(frozen=True, slots=True)
class GitRagSyncSummary:
    """Summary counts from an atomic Git RAG upsert + prune transaction."""

    documents_upserted: int
    chunks_upserted: int
    edges_upserted: int
    documents_pruned: int
    chunks_pruned: int
    edges_pruned: int


async def _upsert_document_conn(
    conn: AsyncConnection, *, doc: KbDocumentEntity, wid: str, ds_id: str
) -> str:
    doc_scheme = doc.source_scheme if doc.source_scheme in _ALLOWED_DOC_SCHEMES else "git"
    doc_uuid = parse_uuid_or_none(doc.id) or new_uuid7_str()
    row = (
        await conn.execute(
            sa.text(
                """
                INSERT INTO kb_documents (
                    id, doc_key, workspace_id, datasource_id, source_uri,
                    source_scheme, indexing_regime, title, revision_tag,
                    content_sha256, freshness_ttl_days, is_stale
                ) VALUES (
                    CAST(:id AS uuid), :doc_key, CAST(:wid AS uuid),
                    CAST(:ds_id AS uuid), :source_uri, :source_scheme,
                    :indexing_regime, :title, :revision_tag,
                    :content_sha256, :ttl_days, :is_stale
                )
                ON CONFLICT (doc_key) DO UPDATE SET
                    datasource_id = EXCLUDED.datasource_id,
                    source_uri = EXCLUDED.source_uri,
                    source_scheme = EXCLUDED.source_scheme,
                    indexing_regime = EXCLUDED.indexing_regime,
                    title = EXCLUDED.title,
                    revision_tag = EXCLUDED.revision_tag,
                    content_sha256 = EXCLUDED.content_sha256,
                    is_stale = EXCLUDED.is_stale,
                    last_verified_at = NOW()
                WHERE kb_documents.workspace_id = EXCLUDED.workspace_id
                RETURNING id::text
                """
            ),
            {
                "id": doc_uuid,
                "doc_key": doc.doc_key[:128],
                "wid": wid,
                "ds_id": ds_id,
                "source_uri": doc.source_uri,
                "source_scheme": doc_scheme,
                "indexing_regime": doc.indexing_regime,
                "title": doc.title[:255],
                "revision_tag": doc.revision_tag[:128],
                "content_sha256": doc.content_sha256[:64],
                "ttl_days": max(1, int(doc.freshness_ttl_days)),
                "is_stale": bool(doc.is_stale),
            },
        )
    ).scalar_one()
    return str(row)


async def _upsert_chunk_conn(
    conn: AsyncConnection,
    *,
    chunk: KbChunkEntity,
    wid: str,
    persisted_doc_id: str,
    parent_uuid: str | None,
    resolved_default_model_id: str | None,
) -> str:
    c_uuid = parse_uuid_or_none(chunk.id) or new_uuid7_str()
    c_model_id = (
        parse_uuid_or_none(chunk.embedding_model_id) or resolved_default_model_id
        if chunk.embedding is not None
        else None
    )
    vec_literal = (
        _format_halfvec_literal(chunk.embedding)
        if (chunk.embedding is not None and c_model_id is not None)
        else None
    )
    row = (
        await conn.execute(
            sa.text(
                """
                INSERT INTO kb_chunks (
                    id, chunk_key, document_id, workspace_id, datasource_alias,
                    parent_chunk_id, chunk_role, contextual_header, content_text,
                    token_count, embedding, embedding_model_id, embedding_generated_at
                ) VALUES (
                    CAST(:id AS uuid), :chunk_key, CAST(:doc_id AS uuid),
                    CAST(:wid AS uuid), :ds_alias,
                    CAST(:parent_id AS uuid), :chunk_role, :header, :content_text,
                    :token_count, CAST(:vec_lit AS halfvec(1024)),
                    CAST(:model_id AS uuid),
                    CASE
                        WHEN CAST(:model_id AS uuid) IS NOT NULL THEN NOW()
                        ELSE NULL
                    END
                )
                ON CONFLICT (chunk_key) DO UPDATE SET
                    document_id = EXCLUDED.document_id,
                    datasource_alias = EXCLUDED.datasource_alias,
                    parent_chunk_id = EXCLUDED.parent_chunk_id,
                    chunk_role = EXCLUDED.chunk_role,
                    contextual_header = EXCLUDED.contextual_header,
                    content_text = EXCLUDED.content_text,
                    token_count = EXCLUDED.token_count,
                    embedding = EXCLUDED.embedding,
                    embedding_model_id = EXCLUDED.embedding_model_id,
                    embedding_generated_at = EXCLUDED.embedding_generated_at
                WHERE kb_chunks.workspace_id = EXCLUDED.workspace_id
                RETURNING id::text
                """
            ),
            {
                "id": c_uuid,
                "chunk_key": chunk.chunk_key[:128],
                "doc_id": persisted_doc_id,
                "wid": wid,
                "ds_alias": chunk.datasource_alias[:128],
                "parent_id": parent_uuid,
                "chunk_role": chunk.chunk_role,
                "header": chunk.contextual_header,
                "content_text": chunk.content_text,
                "token_count": max(1, int(chunk.token_count)),
                "vec_lit": vec_literal,
                "model_id": c_model_id,
            },
        )
    ).scalar_one()
    return str(row)


async def sync_git_repository_bundles_pg18(
    engine: AsyncEngine,
    *,
    workspace_id: str,
    datasource_id: str,
    repo_uri: str,
    bundles: Sequence[GitDocumentBundle],
    embedding_model_id: str | None = None,
) -> GitRagSyncSummary:
    """Atomically upsert Git docs/chunks/edges and prune obsolete records for `datasource_id`."""
    wid = parse_uuid_or_none(workspace_id)
    ds_id = parse_uuid_or_none(datasource_id)
    if wid is None or ds_id is None:
        return GitRagSyncSummary(0, 0, 0, 0, 0, 0)

    default_model_id = parse_uuid_or_none(embedding_model_id)
    kept_doc_ids: list[str] = []
    deduped_edges: dict[str, CodeGraphEdgeEntity] = {}
    docs_upserted = chunks_upserted = chunks_pruned = 0

    async with engine.begin() as conn:
        ds_exists = (
            await conn.execute(
                sa.text(
                    "SELECT 1 FROM workspace_datasources "
                    "WHERE id = CAST(:ds_id AS uuid) AND workspace_id = CAST(:wid AS uuid) LIMIT 1"
                ),
                {"ds_id": ds_id, "wid": wid},
            )
        ).scalar_one_or_none()
        if ds_exists is None:
            return GitRagSyncSummary(0, 0, 0, 0, 0, 0)

        for bundle in bundles:
            persisted_doc_id = await _upsert_document_conn(
                conn, doc=bundle.document, wid=wid, ds_id=ds_id
            )
            kept_doc_ids.append(persisted_doc_id)
            docs_upserted += 1

            ordered_chunks = sorted(
                bundle.chunks, key=lambda c: 0 if c.parent_chunk_id is None else 1
            )
            chunk_id_map: dict[str, str] = {}
            kept_chunk_ids: list[str] = []
            for chunk in ordered_chunks:
                parent_uuid = (
                    chunk_id_map.get(chunk.parent_chunk_id)
                    if chunk.parent_chunk_id is not None
                    else None
                )
                persisted_chunk_id = await _upsert_chunk_conn(
                    conn,
                    chunk=chunk,
                    wid=wid,
                    persisted_doc_id=persisted_doc_id,
                    parent_uuid=parent_uuid,
                    resolved_default_model_id=default_model_id,
                )
                chunk_id_map[chunk.id] = persisted_chunk_id
                kept_chunk_ids.append(persisted_chunk_id)
                chunks_upserted += 1

            if kept_chunk_ids:
                res_prune_c = await conn.execute(
                    sa.text(
                        "DELETE FROM kb_chunks "
                        "WHERE document_id = CAST(:doc_id AS uuid) "
                        "AND NOT (id::text = ANY(:kept_ids))"
                    ),
                    {"doc_id": persisted_doc_id, "kept_ids": kept_chunk_ids},
                )
            else:
                res_prune_c = await conn.execute(
                    sa.text("DELETE FROM kb_chunks WHERE document_id = CAST(:doc_id AS uuid)"),
                    {"doc_id": persisted_doc_id},
                )
            chunks_pruned += max(0, int(res_prune_c.rowcount or 0))

            for edge in bundle.code_edges:
                deduped_edges.setdefault(edge.edge_key[:128], edge)

        if kept_doc_ids:
            res_prune_d = await conn.execute(
                sa.text(
                    "DELETE FROM kb_documents "
                    "WHERE workspace_id = CAST(:wid AS uuid) "
                    "AND datasource_id = CAST(:ds_id AS uuid) "
                    "AND NOT (id::text = ANY(:kept_ids))"
                ),
                {"wid": wid, "ds_id": ds_id, "kept_ids": kept_doc_ids},
            )
        else:
            res_prune_d = await conn.execute(
                sa.text(
                    "DELETE FROM kb_documents "
                    "WHERE workspace_id = CAST(:wid AS uuid) "
                    "AND datasource_id = CAST(:ds_id AS uuid)"
                ),
                {"wid": wid, "ds_id": ds_id},
            )
        documents_pruned = max(0, int(res_prune_d.rowcount or 0))

        kept_edge_keys = list(deduped_edges.keys())
        for edge_key, edge in deduped_edges.items():
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO code_graph_edges (
                        id, edge_key, workspace_id, source_repo_uri, source_symbol,
                        target_repo_uri, target_symbol, edge_type
                    ) VALUES (
                        CAST(:id AS uuid), :edge_key, CAST(:wid AS uuid),
                        :src_repo, :src_sym, :tgt_repo, :tgt_sym, :edge_type
                    )
                    ON CONFLICT (edge_key) DO UPDATE SET
                        source_repo_uri = EXCLUDED.source_repo_uri,
                        source_symbol = EXCLUDED.source_symbol,
                        target_repo_uri = EXCLUDED.target_repo_uri,
                        target_symbol = EXCLUDED.target_symbol,
                        edge_type = EXCLUDED.edge_type
                    WHERE code_graph_edges.workspace_id = EXCLUDED.workspace_id
                    """
                ),
                {
                    "id": parse_uuid_or_none(edge.id) or new_uuid7_str(),
                    "edge_key": edge_key,
                    "wid": wid,
                    "src_repo": edge.source_repo_uri,
                    "src_sym": edge.source_symbol[:255],
                    "tgt_repo": edge.target_repo_uri,
                    "tgt_sym": edge.target_symbol[:255],
                    "edge_type": edge.edge_type,
                },
            )

        other_sharing = bool(
            (
                await conn.execute(
                    sa.text(
                        "SELECT EXISTS (SELECT 1 FROM workspace_datasources ds "
                        "LEFT JOIN enterprise_connectors ec ON ec.id = ds.connector_id "
                        "WHERE ds.workspace_id = CAST(:wid AS uuid) "
                        "AND COALESCE(NULLIF(BTRIM(ds.uri), ''), ec.base_url) = :repo_uri "
                        "AND ds.id != CAST(:ds_id AS uuid))"
                    ),
                    {"wid": wid, "repo_uri": repo_uri, "ds_id": ds_id},
                )
            ).scalar()
        )
        edge_prune_sql = (
            "DELETE FROM code_graph_edges "
            "WHERE workspace_id = CAST(:wid AS uuid) AND source_repo_uri = :repo_uri"
        )
        edge_params: dict[str, object] = {"wid": wid, "repo_uri": repo_uri}
        if other_sharing:
            edge_prune_sql += " AND edge_key LIKE :tag_like"
            edge_params["tag_like"] = f"%-{datasource_key_tag(datasource_id)}-%"
        if kept_edge_keys:
            edge_prune_sql += " AND NOT (edge_key = ANY(:kept_keys))"
            edge_params["kept_keys"] = kept_edge_keys
        res_prune_e = await conn.execute(sa.text(edge_prune_sql), edge_params)
        edges_pruned = max(0, int(res_prune_e.rowcount or 0))

    return GitRagSyncSummary(
        documents_upserted=docs_upserted,
        chunks_upserted=chunks_upserted,
        edges_upserted=len(deduped_edges),
        documents_pruned=documents_pruned,
        chunks_pruned=chunks_pruned,
        edges_pruned=edges_pruned,
    )
