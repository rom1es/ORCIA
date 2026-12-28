"""PG18 Integration Tests for SQL-Pushed RAG ACL Filtering (`BL-16`, `REQ-16a`, `REQ-16b`).

Proves against real PostgreSQL 18 (`pgvector halfvec(1024)` + `tsvector` GIN):
- Restricted top-5 chunks do NOT starve authorized chunks when `allowed_datasource_aliases` is
  pushed into `vector_candidates`, `lexical_candidates`, and lexical-only BM25 SQL `WHERE` before
  `LIMIT`.
- Empty non-`None` `allowed_datasource_aliases=frozenset()` fails closed and returns `()`.
"""

from __future__ import annotations

from uuid import UUID

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.rag import SqlHybridRagRepository
from orcia_kernel.ids import new_uuid7_str


async def _seed_acl_pushdown_fixture(engine: AsyncEngine) -> tuple[str, list[float]]:
    ws_id = new_uuid7_str()
    ou_id = new_uuid7_str()
    ds_restricted = new_uuid7_str()
    ds_allowed = new_uuid7_str()
    doc_restricted = new_uuid7_str()
    doc_allowed = new_uuid7_str()
    model_id = new_uuid7_str()

    # Restricted chunks have near-identical vector to query and dense matching keywords.
    query_vec = [0.5] + [0.0] * 1023
    restricted_vec = [0.5] + [0.0] * 1023
    allowed_vec = [0.0, 0.5] + [0.0] * 1022

    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                "INSERT INTO workspace_llm_tier_mappings ("
                "id, scope_level, scope_id, inference_tier, effort, provider_slug, "
                "model_family, model_name, endpoint_uri, auth_mode, protocol_mode, "
                "fallback_order, is_active, draining, usage, created_at, updated_at"
                ") VALUES ("
                ":mid, 'GLOBAL', :mid, 'simple', 'balanced', 'openai', "
                "'OpenAI', 'text-embedding-3-small', 'https://api.openai.com/v1', "
                "'none_local', 'openai_compatible', 1, FALSE, FALSE, 'embedding', NOW(), NOW()"
                ")"
            ),
            {"mid": UUID(model_id)},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO org_units (id, slug, name, unit_type) "
                "VALUES (:id, :slug, 'OU ACL Pushdown', 'TEAM')"
            ),
            {"id": UUID(ou_id), "slug": f"ou-acl-{ou_id[:8]}"},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO workspaces (id, slug, name, owner_org_unit_id, visibility_mode) "
                "VALUES (:wid, :slug, 'WS ACL Pushdown', :ou_id, 'STANDARD')"
            ),
            {"wid": UUID(ws_id), "slug": f"ws-acl-{ws_id[:8]}", "ou_id": UUID(ou_id)},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO workspace_datasources ("
                "id, workspace_id, alias, scheme, uri, role, source_nature, freshness_status"
                ") VALUES "
                "(:ds_r, :wid, 'restricted_vault', 'confluence', 'confluence://SECRET/vault', "
                "'CONTRIBUTOR', 'DOCUMENT_KB', 'SYNCED'), "
                "(:ds_a, :wid, 'allowed_kb', 'confluence', 'confluence://PUBLIC/kb', "
                "'CONTRIBUTOR', 'DOCUMENT_KB', 'SYNCED')"
            ),
            {"ds_r": UUID(ds_restricted), "ds_a": UUID(ds_allowed), "wid": UUID(ws_id)},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO kb_documents ("
                "id, doc_key, workspace_id, datasource_id, source_uri, source_scheme, "
                "indexing_regime, title, revision_tag, content_sha256"
                ") VALUES "
                "(:doc_r, :dk_r, :wid, :ds_r, 'confluence://SECRET/vault/spec', 'confluence', "
                "'DOC_PARENT_CHILD', 'Restricted Spec', 'v1', 'sha-acl-r'), "
                "(:doc_a, :dk_a, :wid, :ds_a, 'confluence://PUBLIC/kb/spec', 'confluence', "
                "'DOC_PARENT_CHILD', 'Allowed Spec', 'v1', 'sha-acl-a')"
            ),
            {
                "doc_r": UUID(doc_restricted),
                "doc_a": UUID(doc_allowed),
                "dk_r": f"doc-r-{ws_id[:8]}",
                "dk_a": f"doc-a-{ws_id[:8]}",
                "wid": UUID(ws_id),
                "ds_r": UUID(ds_restricted),
                "ds_a": UUID(ds_allowed),
            },
        )
        vec_r_lit = "[" + ",".join(f"{x:.6f}" for x in restricted_vec) + "]"
        vec_a_lit = "[" + ",".join(f"{x:.6f}" for x in allowed_vec) + "]"
        for i in range(1, 6):
            await conn.execute(
                sa.text(
                    "INSERT INTO kb_chunks ("
                    "id, chunk_key, document_id, workspace_id, datasource_alias, "
                    "chunk_role, contextual_header, content_text, token_count, "
                    "embedding, embedding_model_id, created_at"
                    ") VALUES ("
                    ":cid, :ckey, :doc_id, :wid, 'restricted_vault', "
                    "'CHILD', 'Restricted Policy', "
                    "'settlement ledger policy settlement ledger policy settlement ledger policy', "
                    "12, CAST(:vec AS halfvec(1024)), :mid, NOW()"
                    ")"
                ),
                {
                    "cid": UUID(new_uuid7_str()),
                    "ckey": f"chk-restricted-{i}",
                    "doc_id": UUID(doc_restricted),
                    "wid": UUID(ws_id),
                    "vec": vec_r_lit,
                    "mid": UUID(model_id),
                },
            )
        for i in range(1, 3):
            await conn.execute(
                sa.text(
                    "INSERT INTO kb_chunks ("
                    "id, chunk_key, document_id, workspace_id, datasource_alias, "
                    "chunk_role, contextual_header, content_text, token_count, "
                    "embedding, embedding_model_id, created_at"
                    ") VALUES ("
                    ":cid, :ckey, :doc_id, :wid, 'allowed_kb', "
                    "'CHILD', 'Allowed Policy', "
                    "'settlement ledger policy overview', "
                    "6, CAST(:vec AS halfvec(1024)), :mid, NOW()"
                    ")"
                ),
                {
                    "cid": UUID(new_uuid7_str()),
                    "ckey": f"chk-allowed-{i}",
                    "doc_id": UUID(doc_allowed),
                    "wid": UUID(ws_id),
                    "vec": vec_a_lit,
                    "mid": UUID(model_id),
                },
            )
    return ws_id, query_vec


@pytest.mark.asyncio
async def test_sql_rag_acl_pushdown_prevents_starvation_and_fails_closed_postgres18(
    shared_integration_topology: SharedIntegrationTopology,
) -> None:
    """REQ-16a & REQ-16b: pre-LIMIT SQL ACL pushdown + empty allowlist fail-closed on PG18."""
    engine = create_async_engine(shared_integration_topology.async_database_url)
    try:
        ws_id, query_vec = await _seed_acl_pushdown_fixture(engine)
        session_maker = async_sessionmaker(engine, expire_on_commit=False)
        repo = SqlHybridRagRepository(session_maker)

        # Baseline without ACL filter: all top-5 hits come from restricted_vault (starving allowed)
        unfiltered = await repo.search_hybrid_rrf(
            workspace_id=ws_id,
            query_text="settlement ledger policy",
            query_embedding=tuple(query_vec),
            limit=5,
        )
        assert len(unfiltered) == 5
        assert {h.datasource_alias for h in unfiltered} == {"restricted_vault"}

        # REQ-16a (hybrid vector + BM25): allowed_kb hits returned despite top-5 restricted chunks
        hybrid_allowed = await repo.search_hybrid_rrf(
            workspace_id=ws_id,
            query_text="settlement ledger policy",
            query_embedding=tuple(query_vec),
            allowed_datasource_aliases=frozenset({"allowed_kb"}),
            limit=5,
        )
        assert {h.chunk_key for h in hybrid_allowed} == {"chk-allowed-1", "chk-allowed-2"}
        assert all(h.datasource_alias == "allowed_kb" for h in hybrid_allowed)

        # REQ-16a (lexical-only BM25): allowed_kb hits returned despite top-5 restricted chunks
        lexical_allowed = await repo.search_hybrid_rrf(
            workspace_id=ws_id,
            query_text="settlement ledger policy",
            query_embedding=None,
            allowed_datasource_aliases=frozenset({"allowed_kb"}),
            limit=5,
        )
        assert {h.chunk_key for h in lexical_allowed} == {"chk-allowed-1", "chk-allowed-2"}
        assert all(h.datasource_alias == "allowed_kb" for h in lexical_allowed)

        # REQ-16b (fail closed): empty non-None allowed_datasource_aliases returns zero hits
        assert (
            await repo.search_hybrid_rrf(
                workspace_id=ws_id,
                query_text="settlement ledger policy",
                query_embedding=tuple(query_vec),
                allowed_datasource_aliases=frozenset(),
                limit=5,
            )
            == ()
        )
        assert (
            await repo.search_hybrid_rrf(
                workspace_id=ws_id,
                query_text="settlement ledger policy",
                query_embedding=None,
                allowed_datasource_aliases=frozenset(),
                limit=5,
            )
            == ()
        )
    finally:
        await engine.dispose()
