"""Layer 2 real PG18 + SeaweedFS integration test for AD-26 Phase 3 (`REQ-13..16`)."""

from __future__ import annotations

import hashlib
import io
import json
import os
import zipfile

import httpx
import pytest
import sqlalchemy as sa
import yaml  # type: ignore[import-untyped]
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_pg18_seeds_fixture import seed_org_workspace_admin
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app
from orcia_core.packs import (
    PackImportService,
    PackScopeType,
    SeaweedFsPackCasAdapter,
    WorkspacePacksService,
    build_plugin_asset_cas_key,
    compute_sha256_digest,
    compute_sri_sha256,
)
from orcia_core.permissions import UserIdentity, WorkspaceEntity, WorkspaceMembershipEntity


def _build_plugin_pack_zip(ui_js: bytes, *, scope_id: str) -> tuple[bytes, str]:
    ui_sha = compute_sha256_digest(ui_js)
    apm = {
        "name": "AD26 Phase3 Chart Pack",
        "version": "1.0.0",
        "description": "Integration test Tier 2 plugin pack",
        "x-orcia": {
            "id": "orcia-pack-ad26-p3-chart",
            "slug": "ad26-p3-chart",
            "bundle_kind": "IMPORTED",
            "scope_type": "BU",
            "scope_id": scope_id,
            "assistant_plugins": [
                {
                    "plugin_id": "ad26.p3.chart",
                    "name": "AD26 Chart",
                    "version": "1.0.0",
                    "runtime_tier": "TIER_2_WEBVIEW",
                    "declared_tools": ["read_kpi"],
                    "declared_permissions": ["read"],
                    "ui_assets": [
                        {
                            "path": "ui/bundle.js",
                            "asset_sha256": ui_sha,
                            "mime_type": "text/javascript; charset=utf-8",
                        }
                    ],
                }
            ],
        },
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("apm.yml", yaml.safe_dump(apm, sort_keys=True).encode("utf-8"))
        zf.writestr("ui/bundle.js", ui_js)
    return buf.getvalue(), ui_sha


@pytest.mark.asyncio
async def test_plugin_assets_cas_integrity_tamper_and_mcp_app_pinning_pg18_seaweedfs(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db_url = isolated_worker_pg18_env.async_database_url
    s3_url = isolated_worker_pg18_env.s3_endpoint_url
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("ORCIA_DATABASE_URL", db_url)
    monkeypatch.setenv("ORCIA_SEAWEEDFS_ENDPOINT_URL", s3_url)
    monkeypatch.setenv("S3_ENDPOINT_URL", s3_url)
    monkeypatch.setenv("ORCIA_PG_BOOTSTRAP", "1")
    monkeypatch.setenv("ORCIA_ENABLE_PG_BOOTSTRAP", "1")

    seeded = await seed_org_workspace_admin(
        db_url,
        org_slug="ent-ad26-p3",
        workspace_slug="ws-ad26-p3",
        admin_email="ad26-p3-admin@orcia.test",
    )
    engine = create_async_engine(db_url)
    cas = SeaweedFsPackCasAdapter(
        endpoint_url=s3_url,
        bucket_name=os.environ.get("S3_BUCKET_NAME", "orcia-cas").strip() or "orcia-cas",
    )

    try:
        ui_js = b"export function mount(el){ el.textContent = 'ad26-phase3'; }\n"
        zip_bytes, ui_sha = _build_plugin_pack_zip(ui_js, scope_id=seeded.org_unit_id)
        cas_key = build_plugin_asset_cas_key(ui_sha)

        # 1. Import pack -> persists bundle + SeaweedFS cas/plugins/<sha256> + enriched audit
        import_svc = PackImportService(engine=engine, cas_storage=cas)
        outcome = await import_svc.import_zip_bytes(
            zip_bytes,
            scope_type=PackScopeType.BU,
            scope_id=seeded.org_unit_id,
            actor_id=seeded.admin_user_id,
            actor_email=seeded.admin_email,
        )
        assert await cas.head_plugin_asset(cas_key) is True
        assert await cas.get_plugin_asset(cas_key) == ui_js

        async with engine.connect() as conn:
            m_raw = (
                await conn.execute(
                    sa.text(
                        "SELECT manifest_jsonb FROM declarative_pack_bundles "
                        "WHERE id = CAST(:bid AS uuid)"
                    ),
                    {"bid": outcome.bundle_id},
                )
            ).scalar_one()
            manifest_dict = m_raw if isinstance(m_raw, dict) else json.loads(str(m_raw))
            assert manifest_dict["assistant_plugins"][0]["ui_assets"][0]["asset_sha256"] == ui_sha

            imp_meta_raw = (
                await conn.execute(
                    sa.text(
                        "SELECT metadata_jsonb FROM audit_ledger "
                        "WHERE event_type = 'PACK_IMPORTED' ORDER BY created_at DESC LIMIT 1"
                    )
                )
            ).scalar_one()
            imp_meta = (
                imp_meta_raw if isinstance(imp_meta_raw, dict) else json.loads(str(imp_meta_raw))
            )
            assert "ad26.p3.chart" in imp_meta["plugin_ids"]
            assert imp_meta["plugin_tiers"]["ad26.p3.chart"] == "TIER_2_WEBVIEW"
            assert imp_meta["cas_object_key"] == cas_key

        # 2. Activate pack in workspace & verify run_lock_manifests snapshot helper
        ws_packs_svc = WorkspacePacksService(engine=engine)
        await ws_packs_svc.activate_pack(
            workspace_id=seeded.workspace_id,
            pack_slug=outcome.slug,
            bundle_id=outcome.bundle_id,
            actor_id=seeded.admin_user_id,
            actor_email=seeded.admin_email,
        )
        pinned_entries = await ws_packs_svc.enforce_run_start_readiness(
            workspace_id=seeded.workspace_id
        )
        matching_entry = next(e for e in pinned_entries if e.pack_bundle_id == outcome.bundle_id)
        assert matching_entry.pinned_plugin_assets[0]["asset_sha256"] == ui_sha

        # 3. Boot FastAPI app with real composition root (env-configured PG18 + SeaweedFS)
        app = create_app()
        async with app.router.lifespan_context(app):
            auth_svc = app.state.auth_service
            admin_user = UserIdentity(
                id=seeded.admin_user_id,
                email=seeded.admin_email,
                display_name="Shared Admin",
                platform_role="PLATFORM_ADMIN",
                auth_mode="LOCAL",
                human_profile_archetype="ARCHITECT",
                roles=("PLATFORM_ADMIN", "SECOPS"),
                primary_org_unit_id=seeded.org_unit_id,
            )
            writer_user = UserIdentity(
                id="01950000-0000-7000-8000-000000000099",
                email="writer-p3@orcia.test",
                display_name="Writer",
                platform_role="CONTRIBUTOR",
                auth_mode="LOCAL",
                human_profile_archetype="CONTRIBUTOR",
                roles=("CONTRIBUTOR",),
                primary_org_unit_id=seeded.org_unit_id,
            )
            auth_svc.register_user(admin_user)
            auth_svc.register_user(writer_user)
            auth_svc.evaluator.upsert_workspace(
                WorkspaceEntity(
                    id=seeded.workspace_id,
                    slug=seeded.workspace_slug,
                    name="AD26 P3 WS",
                    owner_org_unit_id=seeded.org_unit_id,
                    visibility_mode="STANDARD",
                    ui_visibility_mode="SHARED_ORG",
                )
            )
            auth_svc.evaluator.upsert_membership(
                WorkspaceMembershipEntity(
                    id="m-ad26-p3-adm",
                    workspace_id=seeded.workspace_id,
                    user_id=admin_user.id,
                    role="TEAM_LEAD",
                    access_mode="CONTRIBUTOR_ACTION_REQUIRED",
                )
            )
            admin_tok = auth_svc.jwt_manager.issue_token_pair(
                user_id=admin_user.id,
                email=admin_user.email,
                role=admin_user.platform_role,
                org_unit_id=admin_user.primary_org_unit_id,
                archetype=admin_user.human_profile_archetype,
                auth_mode="LOCAL",
            ).access_token
            writer_tok = auth_svc.jwt_manager.issue_token_pair(
                user_id=writer_user.id,
                email=writer_user.email,
                role=writer_user.platform_role,
                org_unit_id=writer_user.primary_org_unit_id,
                archetype=writer_user.human_profile_archetype,
                auth_mode="LOCAL",
            ).access_token
            admin_hdrs = {"Authorization": f"Bearer {admin_tok}"}
            writer_hdrs = {"Authorization": f"Bearer {writer_tok}"}

            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client:
                # Unapproved Tier 2 asset MUST return 403
                unapproved = await client.get(
                    f"/api/v1/workspaces/{seeded.workspace_id}/packs/{outcome.bundle_id}/plugin-assets/{ui_sha}",
                    headers=admin_hdrs,
                )
                assert unapproved.status_code == 403

                # Approve digest via PATCH /api/v1/settings/entries with If-Match
                init_res = await client.get("/api/v1/admin/mcp-apps", headers=admin_hdrs)
                etag = init_res.json()["etag"]
                app_res = await client.patch(
                    "/api/v1/settings/entries",
                    headers={**admin_hdrs, "If-Match": etag},
                    json={
                        "scope_level": "GLOBAL",
                        "scope_id": "global",
                        "category": "packs",
                        "key": "tier2_plugin_approved_digests",
                        "value_jsonb": {"approved_digests": [ui_sha]},
                    },
                )
                assert app_res.status_code == 200
                etag = app_res.headers["ETag"]

                # Valid pinned asset returns 200 + zero-egress CSP + SRI + immutable
                ok_asset = await client.get(
                    f"/api/v1/workspaces/{seeded.workspace_id}/packs/{outcome.bundle_id}/plugin-assets/{ui_sha}",
                    headers=admin_hdrs,
                )
                assert ok_asset.status_code == 200
                assert ok_asset.content == ui_js
                assert "connect-src 'none'" in ok_asset.headers["Content-Security-Policy"]
                assert "navigate-to" not in ok_asset.headers["Content-Security-Policy"]
                assert "unsafe-eval" not in ok_asset.headers["Content-Security-Policy"]
                assert ok_asset.headers["X-Orcia-SRI"] == compute_sri_sha256(ui_js)
                assert "immutable" in ok_asset.headers["Cache-Control"]

                # Tamper in SeaweedFS CAS -> 409 ERR_PLUGIN_INTEGRITY_MISMATCH + audit_ledger row
                tampered = b"export function mount(){ fetch('https://evil.example'); }\n"
                tamper_resp = await cas._request(
                    method="PUT",
                    key=cas_key,
                    payload=tampered,
                    extra_headers={"Content-Type": "text/javascript; charset=utf-8"},
                )
                assert tamper_resp.status_code in (200, 201, 204)

                bad_asset = await client.get(
                    f"/api/v1/workspaces/{seeded.workspace_id}/packs/{outcome.bundle_id}/plugin-assets/{ui_sha}",
                    headers=admin_hdrs,
                )
                assert bad_asset.status_code == 409
                assert bad_asset.json()["error_code"] == "ERR_PLUGIN_INTEGRITY_MISMATCH"

                async with engine.connect() as conn:
                    mismatch_count = (
                        await conn.execute(
                            sa.text(
                                "SELECT COUNT(*) FROM audit_ledger "
                                "WHERE event_type = 'PLUGIN_INTEGRITY_MISMATCH'"
                            )
                        )
                    ).scalar_one()
                    assert int(mismatch_count) >= 1

                # Non-admin pin denied (403)
                denied_pin = await client.post(
                    "/api/v1/admin/mcp-apps/pin",
                    headers=writer_hdrs,
                    json={"ui_uri": "ui://acme/p3", "snapshot_content": "<div>x</div>"},
                )
                assert denied_pin.status_code == 403

                # Admin pins MCP App ui:// and resolves it (200) vs drifted (422)
                snap = "<div>Pinned P3 App</div>"
                pin_res = await client.post(
                    "/api/v1/admin/mcp-apps/pin",
                    headers={**admin_hdrs, "If-Match": etag},
                    json={"ui_uri": "ui://acme/p3", "snapshot_content": snap},
                )
                assert pin_res.status_code == 200
                pinned_sha = f"sha256:{hashlib.sha256(snap.encode('utf-8')).hexdigest()}"
                assert pin_res.json()["asset_sha256"] == pinned_sha

                res_ok = await client.post(
                    f"/api/v1/workspaces/{seeded.workspace_id}/mcp-apps/resolve",
                    headers=admin_hdrs,
                    json={"ui_uri": "ui://acme/p3", "upstream_sha256": pinned_sha},
                )
                assert res_ok.status_code == 200
                assert res_ok.json()["content"] == snap

                res_drift = await client.post(
                    f"/api/v1/workspaces/{seeded.workspace_id}/mcp-apps/resolve",
                    headers=admin_hdrs,
                    json={"ui_uri": "ui://acme/p3", "upstream_sha256": f"sha256:{'e' * 64}"},
                )
                assert res_drift.status_code == 422
                assert res_drift.json()["error_code"] == "ERR_PLUGIN_DIGEST_UNPINNED"
    finally:
        await engine.dispose()
