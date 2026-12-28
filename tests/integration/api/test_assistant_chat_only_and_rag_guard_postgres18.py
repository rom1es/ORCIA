"""Story 25.5 Layer 2 Vertical HTTP -> PostgreSQL 18 Integration Tests (`AD-24`).

Uses the real Composition Root (`create_app()` + `app.router.lifespan_context(app)`)
with zero `dependency_overrides` and zero manual `app.state.*` injection against
the worker-isolated `SharedIntegrationTopology` (PG18 + Redis 7.4).

Verifies:
1. With `1` active `chat` model and `0` `embedding` model in PG18:
   - `POST /api/v1/assistant/three-speed/turn` returns `200`,
   - `POST /api/v1/assistant/chat/stream` returns `200`,
   - `GET /api/v1/search` returns `200` (`speed2_executed=False`, Speed-1 lexical),
   - `POST /api/v1/ontology-rag/rag/search` returns `422 ERR_NO_ACTIVE_EMBEDDING_MODEL`.
2. `POST /api/v1/workspaces/{ws}/datasources`:
   - `source_nature='DOCUMENT_KB'` returns `422 ERR_NO_ACTIVE_EMBEDDING_MODEL` and
     `SELECT COUNT(*) FROM workspace_datasources` stays `0`,
   - `source_nature='SOURCE_CODE'` returns `201` and persists in PG18 (`SELECT` confirmed).
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from uuid import UUID

import pytest
import pytest_asyncio
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app


@pytest_asyncio.fixture
async def real_lifespan_client_factory(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Callable[[], AbstractAsyncContextManager[AsyncClient]], str]:
    pg_url = isolated_worker_pg18_env.async_database_url
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "0")
    monkeypatch.setenv("ORCIA_FORCE_REAL_RUNTIME", "1")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-25-5-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-25-5-vault-key-0001")

    def _open_client() -> AbstractAsyncContextManager[AsyncClient]:
        @asynccontextmanager
        async def _ctx() -> AsyncIterator[AsyncClient]:
            app = create_app()
            assert app.dependency_overrides == {}
            async with (
                app.router.lifespan_context(app),
                AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
            ):
                yield client

        return _ctx()

    return _open_client, pg_url


@pytest.mark.asyncio
async def test_story_25_5_chat_only_assistant_and_rag_datasource_guard_postgres18(
    real_lifespan_client_factory: tuple[
        Callable[[], AbstractAsyncContextManager[AsyncClient]], str
    ],
) -> None:
    open_client, pg_url = real_lifespan_client_factory
    engine = create_async_engine(pg_url)
    try:
        async with open_client() as client:
            # 1. Bootstrap Day-0 admin -> real JWT Bearer
            r_admin = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin.255@orcia.test",
                    "display_name": "Admin 25.5",
                    "password": "OrciaAdmin!2026",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert r_admin.status_code == 200, r_admin.text
            admin_token = r_admin.json()["access_token"]
            auth = {"Authorization": f"Bearer {admin_token}"}

            # 2. Create OrgUnit + Workspace in PG18
            r_bu = await client.post(
                "/api/v1/org-units",
                headers=auth,
                json={"name": "BU 25.5", "slug": "bu-255", "kind": "BU"},
            )
            assert r_bu.status_code == 200, r_bu.text
            bu_id = r_bu.json()["id"]

            r_ws = await client.post(
                "/api/v1/workspaces",
                headers=auth,
                json={
                    "name": "Espace 25.5",
                    "slug": "espace-255",
                    "visibility_mode": "STANDARD",
                    "lifecycle_phase": "BUILD",
                    "owner_org_unit_id": bu_id,
                },
            )
            assert r_ws.status_code == 201, r_ws.text
            ws_id = r_ws.json()["id"]

            # 3. Configure 1 active chat model and 0 embedding models in PG18
            r_chat_model = await client.post(
                "/api/v1/settings/ai-models/mappings",
                headers=auth,
                json={
                    "scope_level": "GLOBAL",
                    "display_name": "Chat GPT-4o Mini",
                    "inference_tier": "medium",
                    "effort": "balanced",
                    "provider_slug": "openai",
                    "model_family": "OpenAI",
                    "model_name": "gpt-4o-mini",
                    "endpoint_uri": "https://api.openai.com/v1",
                    "auth_mode": "none_local",
                    "protocol_mode": "openai_compatible",
                    "usage": "chat",
                },
            )
            assert r_chat_model.status_code in (200, 201), r_chat_model.text

            async with engine.connect() as conn:
                emb_cnt = (
                    await conn.execute(
                        sa.text(
                            "SELECT COUNT(*) FROM workspace_llm_tier_mappings "
                            "WHERE usage = 'embedding' AND is_active = TRUE"
                        )
                    )
                ).scalar_one()
                assert emb_cnt == 0

            # 4. Canonical Assistant /turns + /stream & GET /search return 200/202 with 0 embedding
            r_turn = await client.post(
                "/api/v1/assistant/turns",
                headers=auth,
                json={
                    "workspace_id": ws_id,
                    "user_prompt": "Explique les règles du workspace",
                    "requested_speed": "SPEED_1_FAST",
                },
            )
            assert r_turn.status_code == 202, r_turn.text
            r_stream = await client.get(r_turn.json()["stream_url"], headers=auth)
            assert r_stream.status_code == 200, r_stream.text
            assert "text/event-stream" in r_stream.headers["content-type"]
            assert "event: turn_completed" in r_stream.text

            r_search = await client.get(
                "/api/v1/search",
                headers=auth,
                params={"q": "Espace 25.5", "workspace_id": ws_id},
            )
            assert r_search.status_code == 200, r_search.text
            assert r_search.json()["speed2_executed"] is False

            # Pure RAG search still rejects 422 ERR_NO_ACTIVE_EMBEDDING_MODEL
            r_pure_rag = await client.post(
                "/api/v1/ontology-rag/rag/search",
                headers=auth,
                json={"workspace_id": ws_id, "query_text": "test rag", "top_k": 3},
            )
            assert r_pure_rag.status_code == 422, r_pure_rag.text
            assert r_pure_rag.json()["error_code"] == "ERR_NO_ACTIVE_EMBEDDING_MODEL"

            # 5. Datasource guard: DOCUMENT_KB rejected 422 before INSERT (COUNT remains 0)
            r_ds_doc = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources",
                headers=auth,
                json={
                    "alias": "Confluence Interdite Sans Embedding",
                    "scheme": "confluence",
                    "uri": "https://confluence.corp.local/spaces/ARCH",
                    "source_nature": "DOCUMENT_KB",
                },
            )
            assert r_ds_doc.status_code == 422, r_ds_doc.text
            assert r_ds_doc.json()["error_code"] == "ERR_NO_ACTIVE_EMBEDDING_MODEL"
            assert r_ds_doc.headers["content-type"].startswith("application/problem+json")

            async with engine.connect() as conn:
                ds_count_after_doc = (
                    await conn.execute(
                        sa.text(
                            "SELECT COUNT(*) FROM workspace_datasources WHERE workspace_id = :wid"
                        ),
                        {"wid": UUID(ws_id)},
                    )
                ).scalar_one()
                assert ds_count_after_doc == 0

            # 6. Datasource guard: SOURCE_CODE returns 201 and persists in PG18
            r_ds_code = await client.post(
                f"/api/v1/workspaces/{ws_id}/datasources",
                headers=auth,
                json={
                    "alias": "Repo Core Codegraph",
                    "scheme": "git",
                    "uri": "https://gitlab.corp.local/core/api.git",
                    "source_nature": "SOURCE_CODE",
                    "codegraph_enabled": True,
                },
            )
            assert r_ds_code.status_code == 201, r_ds_code.text
            created_code = r_ds_code.json()
            assert created_code["source_nature"] == "SOURCE_CODE"
            ds_code_id = created_code["id"]

            # 6b. PATCH /datasources switching SOURCE_CODE -> DOCUMENT_KB without embedding -> 422
            r_ds_patch = await client.patch(
                f"/api/v1/workspaces/{ws_id}/datasources/{ds_code_id}",
                headers=auth,
                json={"source_nature": "DOCUMENT_KB"},
            )
            assert r_ds_patch.status_code == 422, r_ds_patch.text
            assert r_ds_patch.json()["error_code"] == "ERR_NO_ACTIVE_EMBEDDING_MODEL"
            assert r_ds_patch.headers["content-type"].startswith("application/problem+json")

            async with engine.connect() as conn:
                ds_row = (
                    await conn.execute(
                        sa.text(
                            "SELECT alias, source_nature FROM workspace_datasources "
                            "WHERE workspace_id = :wid"
                        ),
                        {"wid": UUID(ws_id)},
                    )
                ).fetchone()
                assert ds_row is not None
                assert ds_row[0] == "Repo Core Codegraph"
                assert ds_row[1] == "SOURCE_CODE"

        # 7. Cold reload on a fresh create_app() instance confirms PG18 persistence
        async with open_client() as cold_client:
            r_list = await cold_client.get(
                f"/api/v1/workspaces/{ws_id}/datasources",
                headers=auth,
            )
            assert r_list.status_code == 200, r_list.text
            items = r_list.json()["items"]
            assert len(items) == 1
            assert items[0]["alias"] == "Repo Core Codegraph"
            assert items[0]["source_nature"] == "SOURCE_CODE"
    finally:
        await engine.dispose()
