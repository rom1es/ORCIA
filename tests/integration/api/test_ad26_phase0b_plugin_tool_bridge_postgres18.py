"""AD-26 Phase 0b L2 PG18 + Redis Integration Test (`REQ-04`, `REQ-05`, `INV-1,5`).

Verifies with real `create_app()`, real PostgreSQL 18, and real Redis:
1. Active `PUBLISHED` pack with Tier 2 Webview plugin allows `POST .../plugin-tool-call`.
2. Valid read-only call executes Steps A–E, scrubs PII, and persists `ASSISTANT_TOOL_INVOKED`
   with `origin="TIER2_WEBVIEW"`, `plugin_id`, `pack_bundle_id`, `asset_sha256`, and
   `pii_redacted_count` into PG18 `audit_ledger`.
3. Undeclared tool fails closed with `403` and persists `ASSISTANT_TOOL_DENIED`.
4. Step B SI write halts with `APPROVAL_REQUIRED` + `CONTINUE_IN_PROCESS` and persists
   `HumanArbitrationRequested` into PG18 `domain_events_outbox`.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration.api._pg18_story_26_5_helpers import (
    pg_and_redis_urls,
    real_lifespan_client_factory,
)

__all__ = ["pg_and_redis_urls", "real_lifespan_client_factory"]

GOOD_HEX = "c" * 64
GOOD_SHA = f"sha256:{GOOD_HEX}"


@pytest.mark.asyncio
async def test_ad26_phase0b_plugin_tool_call_pg18_and_redis(
    real_lifespan_client_factory: Any,
    pg_and_redis_urls: tuple[str, str],
) -> None:
    pg_url, _redis_url = pg_and_redis_urls
    open_client, _ = real_lifespan_client_factory
    engine = create_async_engine(pg_url)

    try:
        async with open_client() as client:
            boot = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin-ad26b@orcia.io",
                    "display_name": "Admin AD26b",
                    "password": "AdminAd26b!StrongPassword",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert boot.status_code == 200, boot.text
            hdrs = {"Authorization": f"Bearer {boot.json()['access_token']}"}
            bu = await client.post(
                "/api/v1/org-units",
                headers=hdrs,
                json={"name": "BU AD26b", "slug": "bu-ad26b", "kind": "BU"},
            )
            assert bu.status_code in (200, 201), bu.text
            ws = await client.post(
                "/api/v1/workspaces",
                headers=hdrs,
                json={
                    "name": "WS AD26b",
                    "slug": "ws-ad26b",
                    "owner_org_unit_id": bu.json()["id"],
                    "visibility_mode": "STANDARD",
                },
            )
            assert ws.status_code in (200, 201), ws.text
            ws_id = str(ws.json()["id"])

            bundle_id = str(uuid.uuid4())
            act_id = str(uuid.uuid4())
            manifest_json = json.dumps(
                {
                    "x-orcia": {
                        "assistant_plugins": [
                            {
                                "id": "mermaid-wv",
                                "tier": "TIER_2_WEBVIEW",
                                "asset_sha256": GOOD_SHA,
                                "declared_tools": ["ontology.lookup"],
                                "declared_permissions": ["read"],
                            }
                        ]
                    }
                }
            )
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO declarative_pack_bundles (
                            id, pack_id, slug, name, version, rbac_namespace,
                            archive_sha256, bundle_sha256, manifest_yaml, manifest_jsonb,
                            bundle_kind, scope_type, scope_id, status, source_origin
                        )
                        VALUES (
                            CAST(:id AS uuid), :pid, 'ad26b-pack', 'AD26b Pack', '1.0.0', 'default',
                            :asha, :asha, 'name: ad26b-pack\nversion: 1.0.0\n',
                            CAST(:mjson AS jsonb),
                            'CUSTOM', 'BU', :scope_id, 'PUBLISHED', 'ORCIA_COMPOSER'
                        )
                        """
                    ),
                    {
                        "id": bundle_id,
                        "pid": f"orcia-pack-ad26b-{bundle_id[:8]}",
                        "asha": GOOD_HEX,
                        "mjson": manifest_json,
                        "scope_id": str(bu.json()["id"]),
                    },
                )
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO workspace_pack_activations (
                            id, workspace_id, pack_bundle_id, pack_slug,
                            priority_order, is_active, activated_by
                        )
                        VALUES (
                            CAST(:id AS uuid), CAST(:ws AS uuid), CAST(:bid AS uuid),
                            'ad26b-pack', 1, TRUE, 'system'
                        )
                        """
                    ),
                    {"id": act_id, "ws": ws_id, "bid": bundle_id},
                )

            # Unapproved Tier 2 activation fails closed with 403 ERR_TIER2_PLUGIN_APPROVAL_REQUIRED
            r_act = await client.post(
                f"/api/v1/workspaces/{ws_id}/packs/ad26b-pack/activate", headers=hdrs
            )
            assert r_act.status_code == 403, r_act.text
            assert r_act.json()["error_code"] == "ERR_TIER2_PLUGIN_APPROVAL_REQUIRED"

            # Unapproved Tier 2 plugin-tool-call also fails closed
            r_unapproved_call = await client.post(
                f"/api/v1/workspaces/{ws_id}/assistant/turns/t-pg0/plugin-tool-call",
                headers=hdrs,
                json={
                    "plugin_id": "mermaid-wv",
                    "pack_bundle_id": bundle_id,
                    "tool_name": "ontology.lookup",
                    "arguments": {"query": "ad26"},
                },
            )
            assert r_unapproved_call.status_code == 403
            assert r_unapproved_call.json()["error_code"] == "ERR_TIER2_PLUGIN_APPROVAL_REQUIRED"

            # Approve GOOD_SHA via PATCH /api/v1/settings/entries with real If-Match
            entries = (await client.get("/api/v1/settings/entries", headers=hdrs)).json()
            allow_entry = next(e for e in entries if e["key"] == "tier2_plugin_approved_digests")
            r_patch = await client.patch(
                "/api/v1/settings/entries",
                headers={**hdrs, "If-Match": allow_entry["etag"]},
                json={
                    "scope_level": "GLOBAL",
                    "scope_id": "global",
                    "category": "packs",
                    "key": "tier2_plugin_approved_digests",
                    "value_jsonb": {"approved_digests": [GOOD_SHA]},
                },
            )
            assert r_patch.status_code == 200, r_patch.text

            # Reject scope-global with 400
            r_bad_ws = await client.post(
                "/api/v1/workspaces/scope-global/assistant/turns/t-pg1/plugin-tool-call",
                headers=hdrs,
                json={
                    "plugin_id": "mermaid-wv",
                    "pack_bundle_id": bundle_id,
                    "tool_name": "ontology.lookup",
                    "arguments": {"query": "ad26"},
                },
            )
            assert r_bad_ws.status_code == 400
            assert r_bad_ws.json()["error_code"] == "ERR_WORKSPACE_UUID_REQUIRED"

            # Reject undeclared tool with 403 and unknown plugin_id with 403
            r_deny = await client.post(
                f"/api/v1/workspaces/{ws_id}/assistant/turns/t-pg1/plugin-tool-call",
                headers=hdrs,
                json={
                    "plugin_id": "mermaid-wv",
                    "pack_bundle_id": bundle_id,
                    "tool_name": "codegraph.read_span",
                    "arguments": {"query": "secret"},
                },
            )
            assert r_deny.status_code == 403

            r_unknown_plugin = await client.post(
                f"/api/v1/workspaces/{ws_id}/assistant/turns/t-pg1/plugin-tool-call",
                headers=hdrs,
                json={
                    "plugin_id": "missing-plugin",
                    "pack_bundle_id": bundle_id,
                    "tool_name": "ontology.lookup",
                    "arguments": {"query": "x"},
                },
            )
            assert r_unknown_plugin.status_code == 403

            # Valid read-only call runs Steps A–E and persists audit metadata
            r_ok = await client.post(
                f"/api/v1/workspaces/{ws_id}/assistant/turns/t-pg1/plugin-tool-call",
                headers=hdrs,
                json={
                    "plugin_id": "mermaid-wv",
                    "pack_bundle_id": bundle_id,
                    "tool_name": "ontology.lookup",
                    "arguments": {"query": "test@example.com"},
                    "tool_call_id": "call-pg-1",
                },
            )
            assert r_ok.status_code == 200, r_ok.text
            ok_json = r_ok.json()
            assert ok_json["verdict"] == "EXECUTED"
            assert ok_json["origin"] == "TIER2_WEBVIEW"
            assert "test@example.com" not in ok_json["delimited_output"]
            assert "test@example.com" not in ok_json["raw_scrubbed_summary"]

            # Step B SI write halts with CONTINUE_IN_PROCESS and writes outbox event
            r_v5 = await client.post(
                f"/api/v1/workspaces/{ws_id}/assistant/turns/t-pg1/plugin-tool-call",
                headers=hdrs,
                json={
                    "plugin_id": "mermaid-wv",
                    "pack_bundle_id": bundle_id,
                    "tool_name": "ontology.lookup",
                    "arguments": {"query": "x", "is_si_write": True},
                    "tool_call_id": "call-pg-v5",
                },
            )
            assert r_v5.status_code == 200, r_v5.text
            v5_data = r_v5.json()
            assert v5_data["verdict"] == "APPROVAL_REQUIRED"
            assert v5_data["approval_proposal"]["transition_action"] == "CONTINUE_IN_PROCESS"

        async with engine.connect() as conn:
            audit_rows = (
                (
                    await conn.execute(
                        sa.text(
                            "SELECT event_type, metadata_jsonb FROM audit_ledger "
                            "WHERE workspace_id = CAST(:ws AS uuid) "
                            "AND event_type IN ('ASSISTANT_TOOL_INVOKED', 'ASSISTANT_TOOL_DENIED')"
                        ),
                        {"ws": ws_id},
                    )
                )
                .mappings()
                .all()
            )
            assert any(
                r["event_type"] == "ASSISTANT_TOOL_INVOKED"
                and (r["metadata_jsonb"] or {}).get("origin") == "TIER2_WEBVIEW"
                and (r["metadata_jsonb"] or {}).get("plugin_id") == "mermaid-wv"
                and (r["metadata_jsonb"] or {}).get("pack_bundle_id") == bundle_id
                and (r["metadata_jsonb"] or {}).get("asset_sha256") == GOOD_SHA
                and "pii_redacted_count" in (r["metadata_jsonb"] or {})
                for r in audit_rows
            )
            assert any(
                r["event_type"] == "ASSISTANT_TOOL_DENIED"
                and (r["metadata_jsonb"] or {}).get("origin") == "TIER2_WEBVIEW"
                for r in audit_rows
            )
            outbox_count = (
                await conn.execute(
                    sa.text(
                        "SELECT COUNT(*) FROM domain_events_outbox "
                        "WHERE workspace_id = CAST(:ws AS uuid) "
                        "AND event_type = 'HumanArbitrationRequested'"
                    ),
                    {"ws": ws_id},
                )
            ).scalar_one()
            assert int(outbox_count) >= 1
    finally:
        await engine.dispose()
