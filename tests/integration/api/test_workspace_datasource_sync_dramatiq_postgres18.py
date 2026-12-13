"""L2 PG18 + Redis Integration Tests: Dramatiq Plumbing, Truthful Sync & Advisory Lock (Story 1)."""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

import dramatiq
import pytest
import redis as sync_redis
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.bootstrap import trigger_workspace_datasource_sync_on_postgres18
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.rag.errors import (
    NoActiveEmbeddingModelError,
    RagReindexInProgressError,
)


def _drain_redis_indexing_messages(redis_client: sync_redis.Redis) -> list[dict[str, Any]]:
    """Pop all queued messages from Dramatiq's Redis `indexing` queue."""
    messages: list[dict[str, Any]] = []
    while True:
        raw_id = redis_client.lpop("dramatiq:indexing")
        if raw_id is None:
            break
        msg_id = raw_id.decode("utf-8") if isinstance(raw_id, bytes) else str(raw_id)
        payload = redis_client.hget("dramatiq:indexing.msgs", msg_id)
        if payload is not None:
            redis_client.hdel("dramatiq:indexing.msgs", msg_id)
            raw_json = payload.decode("utf-8") if isinstance(payload, bytes) else str(payload)
            messages.append(json.loads(raw_json))
    return messages


async def _seed_workspace_and_lead(database_url: str) -> tuple[str, str]:
    ws_id = str(UUID(new_uuid7_str()))
    karim_id = UUID("0192c4e0-0000-7000-8000-000000000601")
    engine = create_async_engine(database_url)
    try:
        async with engine.begin() as conn:
            ou_id = (await conn.execute(sa.text("SELECT id FROM org_units LIMIT 1;"))).scalar()
            if ou_id is None:
                ou_id = UUID(new_uuid7_str())
                await conn.execute(
                    sa.text(
                        "INSERT INTO org_units (id, slug, name, unit_type) "
                        "VALUES (:id, :slug, 'Test OU', 'TEAM') ON CONFLICT (id) DO NOTHING;"
                    ),
                    {"id": ou_id, "slug": f"ou-{ws_id[:8]}"},
                )
            wid = UUID(ws_id)
            await conn.execute(
                sa.text(
                    "INSERT INTO workspaces (id, slug, name, owner_org_unit_id, visibility_mode) "
                    "VALUES (:id, :slug, 'Story 1 Sync WS', :ou_id, 'STANDARD') "
                    "ON CONFLICT (id) DO NOTHING;"
                ),
                {"id": wid, "slug": f"ws-{ws_id[:8]}", "ou_id": ou_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO users (id, email, display_name, auth_mode, "
                    "human_profile_archetype, platform_role, primary_org_unit_id, is_active) "
                    "VALUES (:id, 'karim.admin@orcia.io', 'Karim', 'HYBRID', "
                    "'SECOPS', 'PLATFORM_ADMIN', :ou_id, TRUE) ON CONFLICT (id) DO NOTHING;"
                ),
                {"id": karim_id, "ou_id": ou_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO workspace_memberships (id, workspace_id, user_id, role, "
                    "access_mode) VALUES (:mid, :wid, :uid, 'TEAM_LEAD', "
                    "'CONTRIBUTOR_ACTION_REQUIRED') ON CONFLICT (id) DO NOTHING;"
                ),
                {"mid": UUID(new_uuid7_str()), "wid": wid, "uid": karim_id},
            )
    finally:
        await engine.dispose()
    return ws_id, str(karim_id)


def _build_api_client(
    database_url: str,
    redis_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[AsyncClient, object]:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("REDIS_URL", redis_url)
    monkeypatch.setenv("ORCIA_API_STUB_BROKER", "0")
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-1-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-1-vault-key-0001")
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)

    from orcia_api.dependencies.core_and_lifespan import initialize_app_services
    from orcia_api.main import create_app

    app = create_app()
    initialize_app_services(app)
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test"), app


@pytest.mark.asyncio
async def test_source_code_lifecycle_post_patch_sync_delete_and_broker_fallback_pg18_redis(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-01, REQ-03: Truthful INDEXING, 0 stubs, Redis msgs, compensation, DELETE."""
    database_url = isolated_worker_pg18_env.async_database_url
    redis_url = isolated_worker_pg18_env.redis_url
    redis_client = sync_redis.Redis.from_url(redis_url)
    redis_client.flushdb()

    ws_id, _ = await _seed_workspace_and_lead(database_url)
    headers = {"X-Orcia-Persona": "karim"}
    previous_broker = dramatiq.get_broker()

    client, app = _build_api_client(database_url, redis_url, monkeypatch)
    engine = create_async_engine(database_url)
    try:
        async with client:
            # 1-2. POST SOURCE_CODE -> INDEXING, 0 stubs, 1 Redis msg; duplicate 409 -> 0 msgs
            repo_uri = "https://gitlab.corp.local/org/service-a.git"
            src_body = {
                "alias": "Service A",
                "scheme": "git",
                "uri": repo_uri,
                "source_nature": "SOURCE_CODE",
                "sync_mode": "WEBHOOK_PUSH",
                "target_ref": "main",
                "codegraph_enabled": True,
            }
            r_post = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources", headers=headers, json=src_body
            )
            assert r_post.status_code == 201, r_post.text
            ds_data = r_post.json()
            ds_id = ds_data["id"]
            assert ds_data["codegraph_status"] == "INDEXING"
            assert ds_data["freshness_status"] != "SYNCED"

            msgs_post = _drain_redis_indexing_messages(redis_client)
            assert len(msgs_post) == 1
            assert msgs_post[0]["actor_name"] == "codegraph_indexer"
            assert msgs_post[0]["args"][:2] == [ws_id, ds_id]

            r_dup = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources", headers=headers, json=src_body
            )
            assert r_dup.status_code == 409
            assert _drain_redis_indexing_messages(redis_client) == []

            # 3-4. Alias-only PATCH -> 0 msgs; target_ref PATCH -> INDEXING, 1 msg
            r_alias = await client.patch(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds_id}",
                headers=headers,
                json={"alias": "Service A Renamed"},
            )
            assert r_alias.status_code == 200
            assert _drain_redis_indexing_messages(redis_client) == []
            r_ref = await client.patch(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds_id}",
                headers=headers,
                json={"target_ref": "release/v2"},
            )
            assert r_ref.status_code == 200 and r_ref.json()["codegraph_status"] == "INDEXING"
            assert len(_drain_redis_indexing_messages(redis_client)) == 1

            # 5. Manual sync -> INDEXING, 0 stub kb_documents/kb_chunks, 1 message
            r_sync = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds_id}/sync", headers=headers
            )
            assert r_sync.status_code == 200, r_sync.text
            assert r_sync.json()["datasource"]["codegraph_status"] == "INDEXING"
            assert r_sync.json()["datasource"]["freshness_status"] != "SYNCED"
            assert len(_drain_redis_indexing_messages(redis_client)) == 1
            async with engine.connect() as conn:
                stub_sql = sa.text("SELECT COUNT(*) FROM kb_documents WHERE datasource_id = :ds_id")
                assert (await conn.execute(stub_sql, {"ds_id": UUID(ds_id)})).scalar_one() == 0

            # 6. Broker outage during sync/POST/PATCH -> SYNC_ERROR / ERROR (no stuck INDEXING)
            orig_enqueue = app.state.dramatiq_broker.enqueue  # type: ignore[attr-defined]

            def _boom(*_a: object, **_kw: object) -> None:
                raise ConnectionError("redis unreachable")

            monkeypatch.setattr(app.state.dramatiq_broker, "enqueue", _boom)  # type: ignore[attr-defined]
            r_outage = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds_id}/sync",
                headers=headers,
            )
            assert r_outage.status_code == 200, r_outage.text
            assert r_outage.json()["datasource"]["freshness_status"] == "SYNC_ERROR"
            assert r_outage.json()["datasource"]["codegraph_status"] == "ERROR"

            # VG-1: POST & PATCH outage hit mark_datasource_dispatch_failed_on_postgres18(conn=None)
            r_post_outage = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources",
                headers=headers,
                json={
                    "alias": "Service Outage",
                    "scheme": "git",
                    "uri": "https://gitlab.corp.local/org/service-outage.git",
                    "source_nature": "SOURCE_CODE",
                    "codegraph_enabled": True,
                },
            )
            assert r_post_outage.status_code == 201, r_post_outage.text
            outage_id = r_post_outage.json()["id"]
            assert r_post_outage.json()["freshness_status"] == "SYNC_ERROR"
            assert r_post_outage.json()["codegraph_status"] == "ERROR"

            r_patch_outage = await client.patch(
                f"/api/v1/workspaces/{ws_id}/datasources/{outage_id}",
                headers=headers,
                json={"target_ref": "hotfix/v3"},
            )
            assert r_patch_outage.status_code == 200, r_patch_outage.text
            assert r_patch_outage.json()["freshness_status"] == "SYNC_ERROR"
            assert r_patch_outage.json()["codegraph_status"] == "ERROR"
            async with engine.connect() as conn:
                db_st = await conn.execute(
                    sa.text(
                        "SELECT freshness_status, codegraph_status "
                        "FROM workspace_datasources WHERE id = :id"
                    ),
                    {"id": UUID(outage_id)},
                )
                assert tuple(db_st.one()) == ("SYNC_ERROR", "ERROR")

            monkeypatch.setattr(app.state.dramatiq_broker, "enqueue", orig_enqueue)  # type: ignore[attr-defined]

            # 7. Seed kb_documents, kb_chunks, and code_graph_edges -> DELETE cascades
            doc_id, wid_u = UUID(new_uuid7_str()), UUID(ws_id)
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        "INSERT INTO kb_documents (id, doc_key, workspace_id, datasource_id, "
                        "source_uri, source_scheme, indexing_regime, title, revision_tag, "
                        "content_sha256) VALUES (:id, :dk, :wid, :dsid, :uri, 'git', "
                        "'CODE_AST_GRAPH', 'doc', 'rev', 'abc')"
                    ),
                    {
                        "id": doc_id,
                        "dk": f"dk-{doc_id}",
                        "wid": wid_u,
                        "dsid": UUID(ds_id),
                        "uri": repo_uri,
                    },
                )
                await conn.execute(
                    sa.text(
                        "INSERT INTO kb_chunks (id, chunk_key, document_id, workspace_id, "
                        "datasource_alias, chunk_role, contextual_header, content_text, "
                        "token_count) VALUES (:id, :ck, :doc_id, :wid, 'Service A', "
                        "'AST_SYMBOL', 'hdr', 'fn main()', 3)"
                    ),
                    {
                        "id": UUID(new_uuid7_str()),
                        "ck": f"ck-{doc_id}",
                        "doc_id": doc_id,
                        "wid": wid_u,
                    },
                )
                await conn.execute(
                    sa.text(
                        "INSERT INTO code_graph_edges (id, edge_key, workspace_id, "
                        "source_repo_uri, source_symbol, target_repo_uri, target_symbol, "
                        "edge_type) VALUES (:id, :ek, :wid, :uri, 'A', :uri, 'B', 'CALLS')"
                    ),
                    {
                        "id": UUID(new_uuid7_str()),
                        "ek": f"ek-{doc_id}",
                        "wid": wid_u,
                        "uri": repo_uri,
                    },
                )

            r_del = await client.delete(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds_id}", headers=headers
            )
            assert r_del.status_code == 200
            assert len(_drain_redis_indexing_messages(redis_client)) == 1
            async with engine.connect() as conn:
                assert (
                    await conn.execute(
                        sa.text("SELECT COUNT(*) FROM kb_documents WHERE id = :id"), {"id": doc_id}
                    )
                ).scalar_one() == 0
                assert (
                    await conn.execute(
                        sa.text("SELECT COUNT(*) FROM code_graph_edges WHERE workspace_id = :wid"),
                        {"wid": wid_u},
                    )
                ).scalar_one() == 0

            # Idempotent DELETE when disk graph dir is missing & broker raises
            ds2_body = {
                "alias": "Service B",
                "scheme": "git",
                "uri": "https://gitlab.corp.local/org/service-b.git",
                "source_nature": "SOURCE_CODE",
                "codegraph_enabled": True,
            }
            ds2_id = (
                await client.post(
                    f"/api/v1/workspaces/{ws_id}/datasources", headers=headers, json=ds2_body
                )
            ).json()["id"]
            _drain_redis_indexing_messages(redis_client)
            monkeypatch.setattr(app.state.dramatiq_broker, "enqueue", _boom)  # type: ignore[attr-defined]
            r_del2 = await client.delete(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds2_id}", headers=headers
            )
            assert r_del2.status_code == 200
            monkeypatch.setattr(app.state.dramatiq_broker, "enqueue", orig_enqueue)  # type: ignore[attr-defined]

            # 8. Non-SOURCE_CODE 422 & 503 guards preserved with 0 codegraph_indexer msgs
            r_doc = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources",
                headers=headers,
                json={
                    "alias": "Confluence Docs",
                    "scheme": "confluence",
                    "uri": "https://confluence.local/SPACE",
                    "source_nature": "DOCUMENT_KB",
                },
            )
            assert r_doc.status_code == 422
            assert _drain_redis_indexing_messages(redis_client) == []

            doc_ds_id = str(UUID(new_uuid7_str()))
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        "INSERT INTO workspace_datasources "
                        "(id, workspace_id, alias, scheme, uri, role, "
                        "source_nature, freshness_status) "
                        "VALUES (:id, :wid, 'Direct Doc DS', 'confluence', "
                        "'https://confluence.local/S', 'read_only_corpus', "
                        "'DOCUMENT_KB', 'PENDING_INITIAL_SYNC')"
                    ),
                    {"id": UUID(doc_ds_id), "wid": UUID(ws_id)},
                )
            with pytest.raises(NoActiveEmbeddingModelError):
                await trigger_workspace_datasource_sync_on_postgres18(
                    engine, workspace_id=ws_id, datasource_id=doc_ds_id
                )

            r_emb = await client.post(
                "/api/v1/settings/ai-models/mappings",
                headers=headers,
                json={
                    "scope_level": "GLOBAL",
                    "scope_id": "0192c4e0-0000-7000-8000-000000000001",
                    "display_name": "Ollama BGE-M3",
                    "inference_tier": "simple",
                    "provider_slug": "ollama",
                    "model_family": "BGE",
                    "model_name": "bge-m3:latest",
                    "endpoint_uri": "http://127.0.0.1:11434/v1",
                    "auth_mode": "none_local",
                    "protocol_mode": "openai_compatible",
                    "usage": "embedding",
                },
            )
            assert r_emb.status_code == 201, r_emb.text
            emb_id = UUID(r_emb.json()["id"])
            job_id = UUID(new_uuid7_str())
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        "INSERT INTO rag_reindexing_jobs "
                        "(id, target_model_id, target_model_name, status, progress_percentage) "
                        "VALUES (:jid, :mid, 'bge-m3:latest', 'IN_PROGRESS', 42)"
                    ),
                    {"jid": job_id, "mid": emb_id},
                )
            with pytest.raises(RagReindexInProgressError):
                await trigger_workspace_datasource_sync_on_postgres18(
                    engine, workspace_id=ws_id, datasource_id=doc_ds_id
                )
            assert _drain_redis_indexing_messages(redis_client) == []

            # VG-3: DELETE of DOCUMENT_KB and DELETE returning 404 enqueue 0 messages
            r_del_doc = await client.delete(
                f"/api/v1/workspaces/{ws_id}/datasources/{doc_ds_id}", headers=headers
            )
            assert (
                r_del_doc.status_code == 200 and _drain_redis_indexing_messages(redis_client) == []
            )
            r_del_404 = await client.delete(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds_id}", headers=headers
            )
            assert (
                r_del_404.status_code == 404 and _drain_redis_indexing_messages(redis_client) == []
            )
    finally:
        from orcia_api.dependencies._dramatiq_broker import close_api_dramatiq_broker

        close_api_dramatiq_broker(app)  # type: ignore[arg-type]
        dramatiq.set_broker(previous_broker)
        redis_client.close()
        await engine.dispose()
