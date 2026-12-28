"""Stories 23.5 & 24.6 — PG18 + Redis 7.4 Federated Search Scope Isolation & Locale Cache."""

from __future__ import annotations

import json
from typing import Any

import pytest
import redis.asyncio as aioredis
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_kernel.ids import new_uuid7_str


async def _post_json(
    client: AsyncClient, url: str, payload: dict[str, Any], headers: dict[str, str] | None = None
) -> dict[str, Any]:
    resp = await client.post(url, headers=headers, json=payload)
    assert resp.status_code in (200, 201), resp.text
    return dict(resp.json())


async def _setup_admin_team_ws_and_embedding(
    client: AsyncClient, engine: Any, email: str, password: str, prefix: str
) -> tuple[dict[str, str], str, str, str]:
    boot = await _post_json(
        client,
        "/api/v1/bootstrap/welcome-setup/first-admin",
        {"email": email, "display_name": "Admin", "password": password, "orcia_env": "local"},
    )
    headers = {"Authorization": f"Bearer {boot['access_token']}"}
    bu = await _post_json(
        client,
        "/api/v1/org-units",
        {"name": f"BU {prefix}", "slug": f"bu-{prefix}", "kind": "BU"},
        headers,
    )
    team = await _post_json(
        client,
        "/api/v1/org-units",
        {"name": f"Team {prefix}", "slug": f"team-{prefix}", "kind": "TEAM", "parent_id": bu["id"]},
        headers,
    )
    ws_slug = f"ws-{prefix}"
    await _post_json(
        client,
        "/api/v1/workspaces",
        {
            "name": f"WS {prefix}",
            "slug": ws_slug,
            "owner_org_unit_id": team["id"],
            "visibility_mode": "STANDARD",
        },
        headers,
    )
    async with engine.connect() as conn:
        q = sa.text("SELECT id::text FROM workspaces WHERE slug = :s")
        ws_id = str((await conn.execute(q, {"s": ws_slug})).scalar_one())
    await _post_json(
        client,
        "/api/v1/settings/ai-models/mappings",
        {
            "scope_level": "GLOBAL",
            "scope_id": ws_id,
            "display_name": "Embedding PG18 Test",
            "inference_tier": "simple",
            "effort": "default",
            "provider_slug": "ollama",
            "model_family": "ollama",
            "model_name": "bge-m3:latest",
            "endpoint_uri": "http://127.0.0.1:11434/v1",
            "auth_mode": "none_local",
            "protocol_mode": "openai_compatible",
            "usage": "embedding",
        },
        headers,
    )
    return headers, bu["id"], team["id"], ws_id


async def _create_member_headers(
    client: AsyncClient, admin_headers: dict[str, str], name: str, email: str, team_id: str
) -> dict[str, str]:
    user = await _post_json(
        client,
        "/api/v1/settings/iam/accounts",
        {
            "account_kind": "HUMAN",
            "display_name": name,
            "email": email,
            "principal_id": email,
            "roles": ["CONTRIBUTOR"],
            "team_ids": [team_id],
            "status": "ACTIVE",
        },
        admin_headers,
    )
    login = await _post_json(
        client,
        "/api/v1/auth/login/local",
        {"email": email, "password": user["temporary_password"]},
    )
    return {"Authorization": f"Bearer {login['access_token']}"}


async def _get_search(
    client: AsyncClient,
    headers: dict[str, str],
    q: str,
    ws_id: str,
    include_speed2: str,
    locale: str | None = None,
    force_semantic: bool = False,
) -> dict[str, Any]:
    params: dict[str, str] = {
        "q": q,
        "scope": "ALL_WORKSPACES",
        "workspace_id": ws_id,
        "include_speed2": include_speed2,
    }
    if locale is not None:
        params["locale"] = locale
    if force_semantic:
        params["force_semantic"] = "true"
    resp = await client.get("/api/v1/search", headers=headers, params=params)
    assert resp.status_code == 200, resp.text
    return dict(resp.json())


def _assert_no_alice_leak(
    hits: list[dict[str, Any]], folder_a_id: str, ws_priv_alice_id: str
) -> None:
    hit_ids = {h["item_id"] for h in hits}
    assert f"pg-folder:{folder_a_id}" not in hit_ids
    assert f"pg-workspace:{ws_priv_alice_id}" not in hit_ids
    assert not any("AliceIsoXYZ" in f"{h['title']} {h['snippet']}" for h in hits)


@pytest.mark.asyncio
async def test_story_23_5_federated_search_multi_user_isolation_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    isolated_worker_redis_env: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify multi-user PG18 + Speed 2 cache isolation (0 leak from User A to User B)."""
    _ = isolated_worker_redis_env
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-23-5-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-23-5-vault-key-0001")
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)

    from orcia_api.main import create_app

    app = create_app()
    assert app.dependency_overrides == {}

    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            admin_headers, bu_id, team_a_id, ws_alpha_id = await _setup_admin_team_ws_and_embedding(
                client,
                engine,
                "search.admin@orcia.test",
                "OrciaSearch!2026",  # pragma: allowlist secret
                "iso-235",
            )
            r_team_b = await client.post(
                "/api/v1/org-units",
                headers=admin_headers,
                json={
                    "name": "Équipe Beta",
                    "slug": "team-beta-235",
                    "kind": "TEAM",
                    "parent_id": bu_id,
                },
            )
            assert r_team_b.status_code == 200, r_team_b.text
            team_b_id = r_team_b.json()["id"]
            headers_a = await _create_member_headers(
                client, admin_headers, "Alice Isolée", "alice.isolated@orcia.test", team_a_id
            )
            headers_b = await _create_member_headers(
                client, admin_headers, "Bob Isolé", "bob.isolated@orcia.test", team_b_id
            )

            async with engine.connect() as conn:
                user_a_id = str(
                    (
                        await conn.execute(
                            sa.text(
                                "SELECT id::text FROM users "
                                "WHERE email = 'alice.isolated@orcia.test'"
                            )
                        )
                    ).scalar_one()
                )

            # User A creates her own PRIVATE_USER workspace (`personal_owner_user_id = user_a_id`)
            ws_priv = await _post_json(
                client,
                "/api/v1/workspaces",
                {
                    "name": "Espace Confidentiel AliceIsoXYZ",
                    "slug": "ws-priv-alice-iso-235",
                    "owner_org_unit_id": team_a_id,
                    "visibility_mode": "PRIVATE_USER",
                },
                headers_a,
            )
            assert ws_priv["visibility_mode"] == "PRIVATE_USER"
            ws_priv_alice_id = str(ws_priv["id"])

            async with engine.connect() as conn:
                priv_q = sa.text(
                    "SELECT visibility_mode, settings_jsonb FROM workspaces "
                    "WHERE id = CAST(:wid AS uuid)"
                )
                priv_settings = (await conn.execute(priv_q, {"wid": ws_priv_alice_id})).first()
            assert priv_settings is not None
            assert priv_settings[0] == "CONFIDENTIAL_RESTRICTED"
            assert priv_settings[1]["ui_visibility_mode"] == "PRIVATE_USER"
            assert priv_settings[1]["personal_owner_user_id"] == user_a_id

            # User A creates a PRIVATE folder via real API in ws_alpha_id
            folder_a = await _post_json(
                client,
                "/api/v1/assistant/folders",
                {
                    "workspace_id": ws_alpha_id,
                    "title": "Dossier Secret AliceIsoXYZ",
                    "pinned_notes_markdown": "Note privée confidentielle AliceIsoXYZ",
                    "consolidated_summary": "Données confidentielles réservées à AliceIsoXYZ",
                },
                headers_a,
            )
            folder_a_id = folder_a["folder_id"]

            async with engine.connect() as conn:
                vis_q = sa.text(
                    "SELECT visibility_mode FROM assistant_folders "
                    "WHERE folder_id = CAST(:fid AS uuid)"
                )
                vis_mode = str((await conn.execute(vis_q, {"fid": folder_a_id})).scalar_one())
            assert vis_mode == "PRIVATE"

            # User A searches (Speed 2 enabled) -> sees her PRIVATE folder & PRIVATE_USER workspace
            secret_query = "Confidentiel AliceIsoXYZ Secret"  # pragma: allowlist secret
            a1_json = await _get_search(client, headers_a, secret_query, ws_alpha_id, "true")
            assert a1_json["speed2_executed"] is True
            a1_ids = {h["item_id"] for h in a1_json["hits"]}
            assert f"pg-folder:{folder_a_id}" in a1_ids
            assert f"pg-workspace:{ws_priv_alice_id}" in a1_ids

            a2_json = await _get_search(client, headers_a, secret_query, ws_alpha_id, "true")
            assert a2_json["speed2_cache_hit"] is True

            # User B (distinct unshared CONTRIBUTOR) queries the exact same Speed 2 string -> 0 leak
            b_s1 = await _get_search(client, headers_b, secret_query, ws_alpha_id, "false")
            assert b_s1["hits"] == []

            for expected_hit in (False, True):
                b_json = await _get_search(client, headers_b, secret_query, ws_alpha_id, "true")
                assert b_json["speed2_cache_hit"] is expected_hit
                _assert_no_alice_leak(b_json["hits"], folder_a_id, ws_priv_alice_id)

            # Non-owner PLATFORM_ADMIN must also see 0 leaks from User A's PRIVATE_USER workspace
            admin_json = await _get_search(client, admin_headers, secret_query, ws_alpha_id, "true")
            _assert_no_alice_leak(admin_json["hits"], folder_a_id, ws_priv_alice_id)
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_cmdk_search_filters_help_articles_by_locale_and_isolates_redis_cache(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `GET /api/v1/search` filters HELP_ARTICLE by locale & isolates Redis keys."""
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-24-6-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-24-6-vault-key-0001")
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)

    from orcia_api.main import create_app

    app = create_app()
    assert app.dependency_overrides == {}
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    redis_client = aioredis.from_url(isolated_worker_pg18_env.redis_url, decode_responses=True)
    try:
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            headers, _, team_id, ws_id = await _setup_admin_team_ws_and_embedding(
                client,
                engine,
                "cmdk.admin@orcia.test",
                "OrciaCmdK!2026",  # pragma: allowlist secret
                "cmdk-246",
            )
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO catalog_items (
                            id, resource_id, uri, title, description, resource_type,
                            source_format, version, sha256, cas_key, visibility_scope,
                            owner_org_unit_id, owner_workspace_id, item_type, metadata_jsonb
                        ) VALUES
                        (
                            CAST(:id_fr AS uuid), 'help-cockpit-246-fr', 'orcia://help/cockpit/fr',
                            'Guide CockpitPilot246 Français', 'Piloter les validations humaines',
                            'template', 'ORCIA', '1.0.0', :sha_fr, :cas_fr, 'PUBLISHED_ORG',
                            CAST(:oid AS uuid), NULL, 'HELP_ARTICLE', CAST(:meta_fr AS jsonb)
                        ),
                        (
                            CAST(:id_en AS uuid), 'help-cockpit-246-en', 'orcia://help/cockpit/en',
                            'CockpitPilot246 English Guide', 'Manage human validations and gates',
                            'template', 'ORCIA', '1.0.0', :sha_en, :cas_en, 'PUBLISHED_ORG',
                            CAST(:oid AS uuid), NULL, 'HELP_ARTICLE', CAST(:meta_en AS jsonb)
                        ),
                        (
                            CAST(:id_cat AS uuid), 'cat-agent-cockpitpilot-246',
                            'orcia://agents/cockpitpilot-246', 'Agent CockpitPilot246 Universel',
                            'Assistant transverse multi-langue', 'agent', 'ORCIA', '1.0.0',
                            :sha_cat, :cas_cat, 'PUBLISHED_ORG', CAST(:oid AS uuid), NULL,
                            'CATALOG_RESOURCE', '{}'::jsonb
                        )
                        """
                    ),
                    {
                        "id_fr": new_uuid7_str(),
                        "id_en": new_uuid7_str(),
                        "id_cat": new_uuid7_str(),
                        "oid": team_id,
                        "sha_fr": "1" * 64,
                        "cas_fr": "cas/" + "1" * 64,
                        "sha_en": "2" * 64,
                        "cas_en": "cas/" + "2" * 64,
                        "sha_cat": "3" * 64,
                        "cas_cat": "cas/" + "3" * 64,
                        "meta_fr": json.dumps({"lang": "fr", "bound_routes": ["/cockpit"]}),
                        "meta_en": json.dumps({"lang": "en", "bound_routes": ["/cockpit"]}),
                    },
                )

            # 1 & 2. Search with locale=fr and locale=en -> distinct Speed-2 keys & hits
            fr_json = await _get_search(
                client, headers, "CockpitPilot246", ws_id, "true", locale="fr", force_semantic=True
            )
            fr_ids = [h["item_id"] for h in fr_json["hits"]]
            assert "pg-catalog:help-cockpit-246-fr" in fr_ids
            assert "pg-catalog:cat-agent-cockpitpilot-246" in fr_ids
            assert "pg-catalog:help-cockpit-246-en" not in fr_ids
            assert ":fr:" in (fr_json["speed2_redis_key"] or "")

            en_json = await _get_search(
                client, headers, "CockpitPilot246", ws_id, "true", locale="en", force_semantic=True
            )
            en_ids = [h["item_id"] for h in en_json["hits"]]
            assert "pg-catalog:help-cockpit-246-en" in en_ids
            assert "pg-catalog:cat-agent-cockpitpilot-246" in en_ids
            assert "pg-catalog:help-cockpit-246-fr" not in en_ids
            assert ":en:" in (en_json["speed2_redis_key"] or "")
            assert fr_json["speed2_redis_key"] != en_json["speed2_redis_key"]

            # 3. Verify distinct Speed-2 keys in real Redis 7.4 and warm cache hits per locale
            val_fr = await redis_client.get(fr_json["speed2_redis_key"])
            val_en = await redis_client.get(en_json["speed2_redis_key"])
            assert val_fr is not None
            assert val_en is not None
            assert "help-cockpit-246-en" not in val_fr
            assert "help-cockpit-246-fr" not in val_en

            for loc, kept, excluded in (
                ("fr", "pg-catalog:help-cockpit-246-fr", "pg-catalog:help-cockpit-246-en"),
                ("en", "pg-catalog:help-cockpit-246-en", "pg-catalog:help-cockpit-246-fr"),
            ):
                hit = await _get_search(
                    client,
                    headers,
                    "CockpitPilot246",
                    ws_id,
                    "true",
                    locale=loc,
                    force_semantic=True,
                )
                assert hit["speed2_cache_hit"] is True
                hit_ids = [h["item_id"] for h in hit["hits"]]
                assert kept in hit_ids
                assert excluded not in hit_ids

            # 4. Accept-Language: en-US without locale query param selects EN help only
            hdr_hdrs = {**headers, "Accept-Language": "en-US,en;q=0.9"}
            hdr_json = await _get_search(client, hdr_hdrs, "CockpitPilot246", ws_id, "false")
            hdr_ids = [h["item_id"] for h in hdr_json["hits"]]
            assert "pg-catalog:help-cockpit-246-en" in hdr_ids
            assert "pg-catalog:help-cockpit-246-fr" not in hdr_ids
    finally:
        await redis_client.aclose()
        await engine.dispose()
