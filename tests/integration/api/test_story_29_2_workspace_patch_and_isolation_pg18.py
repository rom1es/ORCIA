"""Story 29.2 (Layer 2 PG18) — Scoped PATCH /workspaces/{id} & CONFIDENTIAL_RESTRICTED isolation."""

from __future__ import annotations

import json

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.integration.api._story_29_2_pg18_boot import (
    boot_real_app_pg18,
    setup_org_and_users_pg18,
)

from orcia_api.routers._personal_workspace_sync import (
    ensure_email_personal_workspace_from_pg,
    ensure_user_personal_workspace_from_pg,
)
from orcia_core.kernel.errors import ScopeAccessDeniedError
from orcia_core.permissions import UserIdentity
from orcia_core.storage.entity_delete_tx import delete_entity_guarded_tx
from orcia_core.workflows import SqlVsmDefinitionsV2Store
from orcia_kernel.ids import new_uuid7_str


@pytest.mark.asyncio
async def test_story_29_2_patch_workspace_and_confidential_isolation_pg18(
    monkeypatch: pytest.MonkeyPatch,
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Real PG18 Composition Root: TEAM_LEAD PATCH, isolation, promotions & CC sync."""
    async with (
        boot_real_app_pg18(monkeypatch, isolated_worker_pg18_env) as (app, engine),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        ctx = await setup_org_and_users_pg18(client)
        admin_hdrs = {"Authorization": f"Bearer {ctx['admin_tok']}"}
        lead_a_hdrs = {"Authorization": f"Bearer {ctx['lead_a_tok']}"}
        dev_a_hdrs = {"Authorization": f"Bearer {ctx['dev_a_tok']}"}
        lead_b_hdrs = {"Authorization": f"Bearer {ctx['lead_b_tok']}"}
        team_a_id = ctx["team_a_id"]
        lead_a_id = ctx["lead_a_id"]
        dev_a_id = ctx["dev_a_id"]

        # Lead A creates a STANDARD workspace in Team A
        r_ws = await client.post(
            "/api/v1/workspaces",
            headers=lead_a_hdrs,
            json={
                "name": "Espace Team A",
                "slug": "ws-team-a-292",
                "visibility_mode": "STANDARD",
                "lifecycle_phase": "BUILD",
                "owner_org_unit_id": team_a_id,
            },
        )
        assert r_ws.status_code == 201, r_ws.text
        ws_id = r_ws.json()["id"]

        # Cross-team Lead B & non-lead Dev A rejected with 403 ERR_SCOPE_ACCESS_DENIED
        for hdrs in (lead_b_hdrs, dev_a_hdrs):
            r_403 = await client.patch(
                f"/api/v1/workspaces/{ws_id}",
                headers=hdrs,
                json={"visibility_mode": "CONFIDENTIAL_RESTRICTED"},
            )
            assert r_403.status_code == 403
            assert r_403.json()["error_code"] == "ERR_SCOPE_ACCESS_DENIED"

        # Lead A transitions workspace to CONFIDENTIAL_RESTRICTED via PATCH
        r_patch = await client.patch(
            f"/api/v1/workspaces/{ws_id}",
            headers=lead_a_hdrs,
            json={"visibility_mode": "CONFIDENTIAL_RESTRICTED", "lifecycle_phase": "RUN"},
        )
        assert r_patch.status_code == 200, r_patch.text
        assert r_patch.json()["visibility_mode"] == "CONFIDENTIAL_RESTRICTED"
        assert r_patch.json()["lifecycle_phase"] == "RUN"

        # Direct SQL SELECT verification on workspaces, memberships & audit_ledger
        async with engine.connect() as conn:  # type: ignore[attr-defined]
            ws_row = (
                await conn.execute(
                    sa.text(
                        "SELECT visibility_mode, settings_jsonb "
                        "FROM workspaces WHERE id = CAST(:id AS uuid)"
                    ),
                    {"id": ws_id},
                )
            ).first()
            assert ws_row is not None
            assert ws_row[0] == "CONFIDENTIAL_RESTRICTED"
            assert ws_row[1]["lifecycle_phase"] == "RUN"
            mem_cnt = int(
                (
                    await conn.execute(
                        sa.text(
                            "SELECT COUNT(*) FROM workspace_memberships "
                            "WHERE workspace_id = CAST(:wid AS uuid) "
                            "AND user_id = CAST(:uid AS uuid)"
                        ),
                        {"wid": ws_id, "uid": lead_a_id},
                    )
                ).scalar()
                or 0
            )
            assert mem_cnt == 1
            audit_cnt = int(
                (
                    await conn.execute(
                        sa.text(
                            "SELECT COUNT(*) FROM audit_ledger "
                            "WHERE workspace_id = CAST(:wid AS uuid) "
                            "AND event_type = 'WORKSPACE_UPDATED'"
                        ),
                        {"wid": ws_id},
                    )
                ).scalar()
                or 0
            )
            assert audit_cnt >= 1

        # Same-team Dev A & cross-team Lead B are isolated from patched CONFIDENTIAL_RESTRICTED
        for bad_hdrs in (dev_a_hdrs, lead_b_hdrs):
            assert (
                await client.get(f"/api/v1/workspaces/{ws_id}/datasources", headers=bad_hdrs)
            ).status_code == 403
            assert (
                await client.get(f"/api/v1/workspaces/{ws_id}/five-tabs", headers=bad_hdrs)
            ).status_code == 403

        # Direct CONFIDENTIAL_RESTRICTED creation isolates non-member Admin too
        r_ws_conf = await client.post(
            "/api/v1/workspaces",
            headers=lead_a_hdrs,
            json={
                "name": "Espace Confidentiel Team A",
                "slug": "ws-conf-team-a-292",
                "visibility_mode": "CONFIDENTIAL_RESTRICTED",
                "lifecycle_phase": "BUILD",
                "owner_org_unit_id": team_a_id,
            },
        )
        assert r_ws_conf.status_code == 201, r_ws_conf.text
        ws_conf_id = r_ws_conf.json()["id"]
        for bad_hdrs in (dev_a_hdrs, admin_hdrs):
            assert (
                await client.get(f"/api/v1/workspaces/{ws_conf_id}/datasources", headers=bad_hdrs)
            ).status_code == 403
            assert (
                await client.get(f"/api/v1/workspaces/{ws_conf_id}/five-tabs", headers=bad_hdrs)
            ).status_code == 403

        # Lead A personal workspace cannot change visibility in place
        r_me = await client.get("/api/v1/workspaces", headers=lead_a_hdrs)
        assert r_me.status_code == 200
        priv_ws = next(w for w in r_me.json()["workspaces"] if w["is_personal"])
        r_priv_patch = await client.patch(
            f"/api/v1/workspaces/{priv_ws['id']}",
            headers=lead_a_hdrs,
            json={"visibility_mode": "STANDARD"},
        )
        assert r_priv_patch.status_code == 403
        assert r_priv_patch.json()["error_code"] == "ERR_PRIVATE_WORKSPACE_VISIBILITY_LOCKED"

        # POST /api/v1/workspaces with visibility_mode=PRIVATE_USER persists owner & isolation
        r_ws_priv = await client.post(
            "/api/v1/workspaces",
            headers=lead_a_hdrs,
            json={
                "name": "Espace Privé Créé 29.2",
                "slug": "ws-priv-292",
                "visibility_mode": "PRIVATE_USER",
                "lifecycle_phase": "BUILD",
                "owner_org_unit_id": team_a_id,
            },
        )
        assert r_ws_priv.status_code == 201, r_ws_priv.text
        ws_priv_id = r_ws_priv.json()["id"]
        assert r_ws_priv.json()["visibility_mode"] == "PRIVATE_USER"
        async with engine.connect() as conn:  # type: ignore[attr-defined]
            priv_row = (
                await conn.execute(
                    sa.text(
                        "SELECT visibility_mode, settings_jsonb "
                        "FROM workspaces WHERE id = CAST(:id AS uuid)"
                    ),
                    {"id": ws_priv_id},
                )
            ).first()
            assert priv_row is not None and priv_row[0] == "CONFIDENTIAL_RESTRICTED"
            assert priv_row[1]["ui_visibility_mode"] == "PRIVATE_USER"
            assert priv_row[1]["personal_owner_user_id"] == lead_a_id

        # Non-member Admin is denied on new PRIVATE_USER & CONFIDENTIAL_RESTRICTED routes
        for target_ws_id in (ws_conf_id, ws_priv_id):
            assert (
                await client.get(
                    f"/api/v1/workspaces/{target_ws_id}/dna-mechanisms", headers=admin_hdrs
                )
            ).status_code == 403
            assert (
                await client.get(
                    f"/api/v1/workspaces/{target_ws_id}/codegraph/tools", headers=admin_hdrs
                )
            ).status_code == 403
            assert (
                await client.post(
                    f"/api/v1/workspaces/{target_ws_id}/datasources/reconcile-staleness",
                    headers=admin_hdrs,
                )
            ).status_code == 403
        assert (
            await client.get(
                "/api/v1/control-center/overview",
                params={"scope_type": "WORKSPACE", "scope_id": ws_priv_id},
                headers=admin_hdrs,
            )
        ).status_code == 403

        # P1-A & P2-2: POST /ontology/promotions & Control Center sync PG18 membership + revocation
        r_con = await client.post(
            "/api/v1/ontology-rag/ontology/concepts",
            headers=lead_a_hdrs,
            json={
                "concept_key": "conf-pg18-term-292",
                "canonical_term": "Terme PG18 Confidentiel",
                "level": "3_WORKSPACE",
                "scope_id": ws_conf_id,
                "definition_text": "Terme confidentiel PG18",
            },
        )
        assert r_con.status_code == 200, r_con.text
        assert (
            await client.post(
                "/api/v1/ontology-rag/ontology/promotions",
                headers=dev_a_hdrs,
                json={"concept_key": "conf-pg18-term-292", "target_level": "3_TEAM"},
            )
        ).status_code == 403

        # Grant Dev A membership in PG18 & clear in-memory cache (cold worker simulation)
        async with engine.begin() as conn:  # type: ignore[attr-defined]
            await conn.execute(
                sa.text(
                    "INSERT INTO workspace_memberships "
                    "(id, workspace_id, user_id, role, access_mode) "
                    "VALUES (:id, CAST(:wid AS uuid), CAST(:uid AS uuid), "
                    "'CONTRIBUTOR', 'CONTRIBUTOR_ACTION_REQUIRED')"
                ),
                {"id": new_uuid7_str(), "wid": ws_conf_id, "uid": dev_a_id},
            )
        app.state.auth_service.evaluator.replace_memberships(())  # type: ignore[attr-defined]
        assert (
            await client.post(
                "/api/v1/ontology-rag/ontology/promotions",
                headers=dev_a_hdrs,
                json={"concept_key": "conf-pg18-term-292", "target_level": "3_TEAM"},
            )
        ).status_code == 200
        assert (
            await client.get(
                "/api/v1/control-center/overview",
                params={"scope_type": "WORKSPACE", "scope_id": ws_conf_id},
                headers=dev_a_hdrs,
            )
        ).status_code == 200

        # Revoke Dev A membership in PG18 -> immediate 403 despite warm evaluator
        async with engine.begin() as conn:  # type: ignore[attr-defined]
            await conn.execute(
                sa.text(
                    "DELETE FROM workspace_memberships "
                    "WHERE workspace_id = CAST(:wid AS uuid) "
                    "AND user_id = CAST(:uid AS uuid)"
                ),
                {"wid": ws_conf_id, "uid": dev_a_id},
            )
        assert (
            await client.post(
                "/api/v1/ontology-rag/ontology/promotions",
                headers=dev_a_hdrs,
                json={"concept_key": "conf-pg18-term-292", "target_level": "3_TEAM"},
            )
        ).status_code == 403
        assert (
            await client.get(
                "/api/v1/control-center/overview",
                params={"scope_type": "WORKSPACE", "scope_id": ws_conf_id},
                headers=dev_a_hdrs,
            )
        ).status_code == 403


@pytest.mark.asyncio
async def test_destructive_delete_routes_entity_tx_and_personal_sync_pg18(
    monkeypatch: pytest.MonkeyPatch,
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """PG18 verification for guarded delete routes, entity_delete_tx rollbacks & personal sync."""
    async with (
        boot_real_app_pg18(monkeypatch, isolated_worker_pg18_env) as (app, engine),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        ctx = await setup_org_and_users_pg18(client)
        admin_hdrs = {"Authorization": f"Bearer {ctx['admin_tok']}"}
        dev_a_hdrs = {"Authorization": f"Bearer {ctx['dev_a_tok']}"}
        lead_a_id, team_a_id = ctx["lead_a_id"], ctx["team_a_id"]

        # Personal workspace sync PG18 branches
        ev = app.state.auth_service.evaluator  # type: ignore[attr-defined]
        lead_u = UserIdentity(
            id=lead_a_id,
            email="leada@orcia.test",
            display_name="Lead A",
            auth_mode="LOCAL",
            human_profile_archetype="TECH_LEAD",
            platform_role="TEAM_LEAD",
            primary_org_unit_id=team_a_id,
        )
        missing_u = UserIdentity(
            id=new_uuid7_str(),
            email="none@orcia.test",
            display_name="None",
            auth_mode="LOCAL",
            human_profile_archetype="DEV",
            platform_role="CONTRIBUTOR",
            primary_org_unit_id=team_a_id,
        )
        assert await ensure_user_personal_workspace_from_pg(engine, lead_u, evaluator=ev)  # type: ignore[arg-type]
        assert await ensure_user_personal_workspace_from_pg(engine, missing_u) is None  # type: ignore[arg-type]
        assert await ensure_email_personal_workspace_from_pg(
            engine, email="LeadA@orcia.test", display_name="Lead A"  # type: ignore[arg-type]
        )
        assert (
            await ensure_email_personal_workspace_from_pg(
                engine, email="nobody@orcia.test", display_name="Nobody"  # type: ignore[arg-type]
            )
            is None
        )

        # Seed workflow_v2, vsm_v2, draft bundle, DNA mechanisms, and ontology concept + children
        wf_uid, vsm_uid = new_uuid7_str(), new_uuid7_str()
        draft_bid, pub_bid = new_uuid7_str(), new_uuid7_str()
        c_locked_uid, c_unlink_uid = new_uuid7_str(), new_uuid7_str()
        c_tgt_uid, ax_uid = new_uuid7_str(), new_uuid7_str()
        wf_id, vsm_id = "wf-del-346a2", "vsm-del-346a2"
        async with engine.begin() as conn:  # type: ignore[attr-defined]
            await conn.execute(
                sa.text(
                    "INSERT INTO workflow_definitions_v2 "
                    "(id, workflow_id, slug, version, status, pack_id, execution_mode, spec_jsonb)"
                    " VALUES (CAST(:id AS uuid), :wid, :wid, '1.0.0', 'published', "
                    "'workspace', 'native_orcia', CAST(:spec AS jsonb))"
                ),
                {
                    "id": wf_uid,
                    "wid": wf_id,
                    "spec": json.dumps({"scope_type": "TEAM", "scope_id": team_a_id}),
                },
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO vsm_definitions_v2 (id, vsm_id, slug, pack_id, title, spec_jsonb)"
                    " VALUES (CAST(:id AS uuid), :vid, :vid, 'workspace', 'VSM 346a2', '{}'::jsonb)"
                ),
                {"id": vsm_uid, "vid": vsm_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO declarative_pack_bundles "
                    "(id, pack_id, slug, name, version, rbac_namespace, bundle_sha256, "
                    "archive_sha256, bundle_kind, scope_type, scope_id, status, source_origin) "
                    "VALUES "
                    "(CAST(:dbid AS uuid), 'p-draft-346', 'draft-346', 'Draft', '1.0.0', "
                    "'draft346', :sha, :sha, 'CUSTOM', 'TEAM', :tid, 'DRAFT', 'APM_ZIP'),"
                    "(CAST(:pbid AS uuid), 'p-pub-346', 'pub-346', 'Pub', '1.0.0', "
                    "'pub346', :sha2, :sha2, 'IMPORTED', 'TEAM', :tid, 'PUBLISHED', 'APM_ZIP')"
                ),
                {
                    "dbid": draft_bid,
                    "pbid": pub_bid,
                    "sha": "c" * 64,
                    "sha2": "d" * 64,
                    "tid": team_a_id,
                },
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO pack_dna_mechanisms (id, pack_bundle_id, mechanism_slug, name, "
                    "starlark_source, source_sha256) VALUES "
                    "(CAST(:d1 AS uuid), CAST(:dbid AS uuid), 'dna-draft-346', 'D', 'x=1', :sha),"
                    "(CAST(:d2 AS uuid), CAST(:pbid AS uuid), 'dna-pub-346', 'P', 'x=1', :sha)"
                ),
                {
                    "d1": new_uuid7_str(),
                    "d2": new_uuid7_str(),
                    "dbid": draft_bid,
                    "pbid": pub_bid,
                    "sha": "e" * 64,
                },
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO ontology_concepts (id, concept_key, canonical_term, level, "
                    "scope_id, definition_text) VALUES "
                    "(CAST(:c1 AS uuid), 'c-lock-346', 'Lock', '3_TEAM', :tid, 'd'),"
                    "(CAST(:c2 AS uuid), 'c-unl-346', 'Unl', '3_TEAM', :tid, 'd'),"
                    "(CAST(:c3 AS uuid), 'c-tgt-346', 'Tgt', '3_TEAM', :tid, 'd')"
                ),
                {"c1": c_locked_uid, "c2": c_unlink_uid, "c3": c_tgt_uid, "tid": team_a_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO ontology_relations (id, relation_key, source_concept_id, "
                    "target_concept_id, relation_type, cardinality, pack_bundle_id) VALUES "
                    "(CAST(:rid AS uuid), 'rel-lock-346', CAST(:c1 AS uuid), CAST(:c3 AS uuid), "
                    "'SUPPORTS', '1..N', CAST(:pbid AS uuid))"
                ),
                {"rid": new_uuid7_str(), "c1": c_locked_uid, "c3": c_tgt_uid, "pbid": pub_bid},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO ontology_axioms (id, axiom_key, concept_id, level, scope_id, "
                    "rule_expression, immutable) VALUES (CAST(:aid AS uuid), 'ax-unl-346', "
                    "CAST(:c2 AS uuid), '3_TEAM', :tid, 'ok == True', FALSE)"
                ),
                {"aid": ax_uid, "c2": c_unlink_uid, "tid": team_a_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO pack_draft_memberships (id, draft_bundle_id, entity_type, "
                    "entity_id, entity_slug, workflow_v2_id, vsm_v2_id, "
                    "ontology_concept_id, ontology_axiom_id) VALUES "
                    "(CAST(:m1 AS uuid), CAST(:dbid AS uuid), 'WORKFLOW_V2', :wid, :wid, "
                    "CAST(:w AS uuid), NULL, NULL, NULL),"
                    "(CAST(:m2 AS uuid), CAST(:dbid AS uuid), 'VSM_V2', :vid, :vid, "
                    "NULL, CAST(:v AS uuid), NULL, NULL),"
                    "(CAST(:m3 AS uuid), CAST(:dbid AS uuid), 'ONTOLOGY_CONCEPT', 'c-unl-346', "
                    "'c-unl-346', NULL, NULL, CAST(:c2 AS uuid), NULL),"
                    "(CAST(:m4 AS uuid), CAST(:dbid AS uuid), 'ONTOLOGY_AXIOM', 'ax-unl-346', "
                    "'ax-unl-346', NULL, NULL, NULL, CAST(:a AS uuid))"
                ),
                {
                    "m1": new_uuid7_str(),
                    "m2": new_uuid7_str(),
                    "m3": new_uuid7_str(),
                    "m4": new_uuid7_str(),
                    "dbid": draft_bid,
                    "wid": wf_id,
                    "vid": vsm_id,
                    "w": wf_uid,
                    "v": vsm_uid,
                    "c2": c_unlink_uid,
                    "a": ax_uid,
                },
            )

        # HTTP delete routes: 404 missing, 403 cross-tenant, 409 draft guard, 200 + eviction
        r_404 = await client.delete("/api/v1/workflows/v2/missing-wf", headers=admin_hdrs)
        r_403 = await client.delete(f"/api/v1/workflows/v2/{wf_id}", headers=dev_a_hdrs)
        r_409 = await client.delete(f"/api/v1/workflows/v2/{wf_id}", headers=admin_hdrs)
        assert r_404.status_code == 404
        assert r_403.status_code == 403
        assert r_409.status_code == 409

        wf_mem = app.state.workflows_v2_sql_store._memory_fallback  # type: ignore[attr-defined]
        wf_mem[f"{wf_id}:1.0.0"], wf_mem["keep:1.0.0"] = {"id": wf_id}, {"id": "keep"}
        r_wf_ok = await client.delete(
            f"/api/v1/workflows/v2/{wf_id}",
            params={"unlink_from_draft_packs": "true"},
            headers=admin_hdrs,
        )
        assert r_wf_ok.status_code == 200
        assert len(r_wf_ok.json()["unlinked_draft_packs"]) == 1
        assert f"{wf_id}:1.0.0" not in wf_mem and "keep:1.0.0" in wf_mem

        wf_uid_2 = new_uuid7_str()
        wf_id_2 = "wf-del-nomem-346a2"
        async with engine.begin() as conn:  # type: ignore[attr-defined]
            await conn.execute(
                sa.text(
                    "INSERT INTO workflow_definitions_v2 "
                    "(id, workflow_id, slug, version, status, pack_id, execution_mode, spec_jsonb)"
                    " VALUES (CAST(:id AS uuid), :wid, :wid, '1.0.0', 'published', "
                    "'workspace', 'native_orcia', CAST(:spec AS jsonb))"
                ),
                {
                    "id": wf_uid_2,
                    "wid": wf_id_2,
                    "spec": json.dumps({"scope_type": "TEAM", "scope_id": team_a_id}),
                },
            )
        monkeypatch.setattr(app.state.workflows_v2_sql_store, "_memory_fallback", None)
        r_wf2 = await client.delete(f"/api/v1/workflows/v2/{wf_id_2}", headers=admin_hdrs)
        assert r_wf2.status_code == 200

        if getattr(app.state, "vsm_v2_sql_store", None) is None:  # type: ignore[arg-type]
            app.state.vsm_v2_sql_store = SqlVsmDefinitionsV2Store(  # type: ignore[attr-defined]
                strict_sql=True
            )
        vsm_mem = app.state.vsm_v2_sql_store._memory_fallback  # type: ignore[attr-defined]
        vsm_mem[vsm_id] = {"id": vsm_id}
        r_vsm_ok = await client.delete(
            f"/api/v1/vsm/{vsm_id}",
            params={"unlink_from_draft_packs": "true"},
            headers=admin_hdrs,
        )
        assert r_vsm_ok.status_code == 200 and vsm_id not in vsm_mem

        # entity_delete_tx PG18: DNA_MECHANISM ownership + ONTOLOGY_CONCEPT child guard & async cb
        with pytest.raises(ScopeAccessDeniedError):
            await delete_entity_guarded_tx(
                engine,  # type: ignore[arg-type]
                entity_type="DNA_MECHANISM",
                entity_id_or_key="dna-pub-346",
            )
        dna_res = await delete_entity_guarded_tx(
            engine,  # type: ignore[arg-type]
            entity_type="DNA_MECHANISM",
            entity_id_or_key="dna-draft-346",
        )
        assert dna_res.deleted_id == "dna-draft-346"

        with pytest.raises(ScopeAccessDeniedError):
            await delete_entity_guarded_tx(
                engine,  # type: ignore[arg-type]
                entity_type="ONTOLOGY_CONCEPT",
                entity_id_or_key="c-lock-346",
            )

        async def _async_auth(_row: dict[str, object]) -> None:
            return None

        c_res = await delete_entity_guarded_tx(
            engine,  # type: ignore[arg-type]
            entity_type="ONTOLOGY_CONCEPT",
            entity_id_or_key="c-unl-346",
            unlink_from_draft_packs=True,
            authorize_target_cb=_async_auth,
        )
        assert c_res.deleted_id == "c-unl-346" and len(c_res.unlinked_draft_packs) == 1
