"""PG18 integration test for D4 soft pack activation & targeted run-start guard (`--no-cov`)."""

from __future__ import annotations

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.integration._workspace_pack_slots_fixture import (
    build_slot_pack_zip,
    seed_story_31_4_topology,
)
from uuid_utils import uuid7

pytestmark = pytest.mark.story("33.2a")


@pytest.mark.asyncio
async def test_soft_pack_activation_exclusion_and_targeted_guard_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify soft activation, plain Assistant & ready pack unblocking, and targeted 422."""
    pg18_url = isolated_worker_pg18_env.async_database_url
    org_id, ws_a, ws_b, admin_id = str(uuid7()), str(uuid7()), str(uuid7()), str(uuid7())
    ds_a_id, ds_b_id, ec_id = str(uuid7()), str(uuid7()), str(uuid7())
    eng = create_async_engine(pg18_url)
    await seed_story_31_4_topology(
        eng,
        org_id=org_id,
        ws_a=ws_a,
        ws_b=ws_b,
        admin_id=admin_id,
        ds_a_id=ds_a_id,
        ds_b_id=ds_b_id,
        ec_id=ec_id,
    )

    from orcia_api.main import create_app

    app = create_app()
    assert app.dependency_overrides == {}
    try:
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            tok = app.state.auth_service.jwt_manager.issue_token_pair(
                user_id=admin_id,
                email="admin314@orcia.test",
                role="PLATFORM_ADMIN",
                org_unit_id=org_id,
                archetype="ARCHITECT",
                auth_mode="LOCAL",
            ).access_token
            hdrs = {"Authorization": f"Bearer {tok}"}

            # Seed chat model mapping so plain Assistant turn executes cleanly to 202
            r_model = await client.post(
                "/api/v1/settings/ai-models/mappings",
                headers=hdrs,
                json={
                    "scope_level": "GLOBAL",
                    "display_name": "Cassette Chat",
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
            assert r_model.status_code in (200, 201), r_model.text

            zip_unbound = build_slot_pack_zip(
                slug="unbound-pack",
                version="1.0.0",
                scope_id=ws_a,
                slots=[
                    {
                        "slot_key": "crm-api",
                        "scheme": "crm",
                        "connector_kind": "mcp:crm",
                        "required": True,
                        "description_fr": "Connecteur CRM",
                        "description_en": "CRM Connector",
                    }
                ],
                with_workflow=True,
            )
            zip_ready = build_slot_pack_zip(
                slug="ready-pack",
                version="1.0.0",
                scope_id=ws_a,
                slots=[{"slot_key": "code-repo", "scheme": "git", "required": True}],
                with_workflow=True,
            )
            for fname, zbytes in (("unbound.zip", zip_unbound), ("ready.zip", zip_ready)):
                imp = await client.post(
                    "/api/v1/packs/import",
                    headers=hdrs,
                    files={"file": (fname, zbytes, "application/zip")},
                    data={"scope_type": "WORKSPACE", "scope_id": ws_a},
                )
                assert imp.status_code == 200, imp.text

            # (d) Strict mode allow_unbound=False -> 422 ERR_PACK_SLOT_UNBOUND
            strict = await client.post(
                f"/api/v1/workspaces/{ws_a}/packs/unbound-pack/activate",
                headers=hdrs,
                json={"allow_unbound": False},
            )
            assert strict.status_code == 422
            assert strict.json()["error_code"] == "ERR_PACK_SLOT_UNBOUND"
            assert "crm-api" in strict.json()["detail"]

            # (a) Soft activation (default) -> 200 + is_active=True + missing_datasource_slots
            soft = await client.post(
                f"/api/v1/workspaces/{ws_a}/packs/unbound-pack/activate",
                headers=hdrs,
            )
            assert soft.status_code == 200, soft.text
            soft_body = soft.json()
            assert soft_body["is_active"] is True
            assert soft_body["readiness_ok"] is False
            assert soft_body["missing_slots"] == ["crm-api"]
            assert soft_body["missing_datasource_slots"] == [
                {
                    "slot_id": "crm-api",
                    "connector_scheme": "crm",
                    "required": True,
                    "label": "Connecteur CRM",
                }
            ]

            # GET /packs reflects identical active & missing_datasource_slots state
            listed = await client.get(f"/api/v1/workspaces/{ws_a}/packs", headers=hdrs)
            assert listed.status_code == 200
            unbound_item = next(p for p in listed.json()["packs"] if p["slug"] == "unbound-pack")
            assert unbound_item["is_active"] is True
            assert unbound_item["readiness_ok"] is False
            assert unbound_item["missing_slots"] == ["crm-api"]
            assert unbound_item["missing_datasource_slots"] == soft_body["missing_datasource_slots"]

            # Bind & activate ready-pack while unbound-pack remains active
            bind_ready = await client.put(
                f"/api/v1/workspaces/{ws_a}/packs/ready-pack/slots",
                headers=hdrs,
                json={
                    "bindings": [
                        {
                            "slot_key": "code-repo",
                            "target_kind": "WORKSPACE_DATASOURCE",
                            "target_id": ds_a_id,
                        }
                    ]
                },
            )
            assert bind_ready.status_code == 200
            act_ready = await client.post(
                f"/api/v1/workspaces/{ws_a}/packs/ready-pack/activate",
                headers=hdrs,
            )
            assert act_ready.status_code == 200
            assert act_ready.json()["readiness_ok"] is True

            # (b1) Plain Assistant turn (workflow_pack_id=None) succeeds while unbound-pack active
            turn_plain = await client.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={"workspace_id": ws_a, "user_prompt": "Summarize workspace status"},
            )
            assert turn_plain.status_code == 202, turn_plain.text

            # (b2) Unrelated ready-pack workflow succeeds & excludes unbound-pack from run_lock
            run_ready = await client.post(
                "/api/v1/workflows/v2/wf-ready-pack/runs",
                headers=hdrs,
                json={"workspace_id": ws_a, "inputs": {"objective": "Deliver"}},
            )
            assert run_ready.status_code == 200, run_ready.text
            run_id = run_ready.json()["run"]["run_id"]
            lock_resp = await client.get(f"/api/v1/runs/{run_id}/lock", headers=hdrs)
            assert lock_resp.status_code == 200
            assert [p["pack_slug"] for p in lock_resp.json()["pinned_packs"]] == ["ready-pack"]

            # (c) Executing targeted unbound pack -> 422 ERR_PACK_SLOT_UNBOUND (workflow + turn)
            blocked_wf = await client.post(
                "/api/v1/workflows/v2/wf-unbound-pack/runs",
                headers=hdrs,
                json={"workspace_id": ws_a, "inputs": {"objective": "Sync CRM"}},
            )
            assert blocked_wf.status_code == 422
            assert blocked_wf.json()["error_code"] == "ERR_PACK_SLOT_UNBOUND"
            assert "crm-api" in blocked_wf.json()["detail"]

            blocked_turn = await client.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={"workspace_id": ws_a, "user_prompt": "Run @unbound-pack/delivery-bot"},
            )
            assert blocked_turn.status_code == 422
            assert blocked_turn.json()["error_code"] == "ERR_PACK_SLOT_UNBOUND"

            # Deactivating unbound-pack keeps inactive targeted workflow failing as before
            assert (
                await client.delete(
                    f"/api/v1/workspaces/{ws_a}/packs/unbound-pack/deactivate",
                    headers=hdrs,
                )
            ).status_code == 200
            inactive_wf = await client.post(
                "/api/v1/workflows/v2/wf-unbound-pack/runs",
                headers=hdrs,
                json={"workspace_id": ws_a, "inputs": {"objective": "Inactive"}},
            )
            assert inactive_wf.status_code == 422
            assert inactive_wf.json()["error_code"] == "ERR_PACK_SLOT_UNBOUND"

        async with eng.connect() as conn:
            active_cnt = (
                await conn.execute(
                    sa.text(
                        "SELECT COUNT(*) FROM workspace_pack_activations "
                        "WHERE workspace_id = CAST(:ws AS uuid) AND is_active = TRUE"
                    ),
                    {"ws": ws_a},
                )
            ).scalar_one()
            assert int(active_cnt) == 1
    finally:
        await eng.dispose()
