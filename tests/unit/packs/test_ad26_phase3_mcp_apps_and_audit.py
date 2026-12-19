"""L1a + Security tests for AD-26 Phase 3 MCP App pinning, CSP, and audit (`REQ-15`, `REQ-16`)."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient
from tests.unit.fakes.in_memory_audit_ledger import InMemoryAuditLedgerSink
from tests.unit.fakes.in_memory_pack_cas import InMemoryPackCasStorage

from orcia_api.middleware.security_headers import build_plugin_asset_csp
from orcia_api.routers.plugin_assets import reset_plugin_security_event_dedup_cache
from orcia_core.packs import PluginDigestUnpinnedError, PluginIntegrityMismatchError
from orcia_core.packs.mcp_app_pinning import (
    build_pinned_mcp_app_record,
    resolve_pinned_mcp_app_descriptor,
)
from orcia_core.permissions import (
    TIER2_PLUGIN_ALLOWLIST_CATEGORY,
    TIER2_PLUGIN_ALLOWLIST_KEY,
    TIER2_PLUGIN_ALLOWLIST_SCOPE_ID,
    TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL,
    extract_pinned_mcp_apps,
)
from orcia_core.permissions._tier2_allowlist import normalize_tier2_allowlist_value
from orcia_core.permissions.errors import ValidationDomainError


def test_zero_egress_plugin_asset_csp_omits_navigate_to_and_unsafe_eval() -> None:
    csp = build_plugin_asset_csp(nonce="abc123", allow_wasm=False)
    assert "default-src 'none'" in csp
    assert "connect-src 'none'" in csp
    assert "script-src 'nonce-abc123'" in csp
    assert "sandbox allow-scripts" in csp
    assert "navigate-to" not in csp
    assert "unsafe-eval" not in csp

    csp_wasm = build_plugin_asset_csp(nonce="xyz", allow_wasm=True)
    assert "'wasm-unsafe-eval'" in csp_wasm
    assert "'unsafe-eval'" not in csp_wasm


def test_mcp_app_pinning_descriptor_and_drift_fail_closed() -> None:
    snap_bytes = b"<div>Pinned KPI</div>"
    rec = build_pinned_mcp_app_record(
        ui_uri="ui://acme/kpi",
        content=snap_bytes,
        mime_type="text/html; charset=utf-8",
        allow_wasm=False,
        declared_tools=["read_kpi"],
        pinned_by="admin-1",
        pinned_at_iso="2026-12-19T12:00:00Z",
    )
    normalized = normalize_tier2_allowlist_value(
        {
            "approved_digests": [rec["asset_sha256"]],
            "pinned_mcp_apps": {"ui://acme/kpi": rec},
        }
    )
    pinned_map = extract_pinned_mcp_apps(normalized)
    resolved = resolve_pinned_mcp_app_descriptor(
        ui_uri="ui://acme/kpi",
        pinned_mcp_apps=pinned_map,
        approved_digests=frozenset([rec["asset_sha256"]]),
        upstream_sha256=rec["asset_sha256"],
    )
    assert resolved.asset_sha256 == rec["asset_sha256"]
    assert resolved.declared_tools == ("read_kpi",)

    # Unpinned URI fails closed with 422
    with pytest.raises(PluginDigestUnpinnedError):
        resolve_pinned_mcp_app_descriptor(
            ui_uri="ui://acme/unknown",
            pinned_mcp_apps=pinned_map,
            approved_digests=frozenset([rec["asset_sha256"]]),
        )

    # Drifted upstream digest fails closed with 422
    with pytest.raises(PluginDigestUnpinnedError):
        resolve_pinned_mcp_app_descriptor(
            ui_uri="ui://acme/kpi",
            pinned_mcp_apps=pinned_map,
            approved_digests=frozenset([rec["asset_sha256"]]),
            upstream_sha256=f"sha256:{'f' * 64}",
        )

    # Non-ui:// scheme rejected in allowlist normalizer
    with pytest.raises(ValidationDomainError):
        normalize_tier2_allowlist_value(
            {
                "approved_digests": [],
                "pinned_mcp_apps": {"https://evil.example/app": rec},
            }
        )


def test_admin_allowlist_patch_emits_audit_and_security_events_dedup(
    seeded_test_app: Any,
) -> None:
    app = seeded_test_app
    reset_plugin_security_event_dedup_cache(app)
    cas = InMemoryPackCasStorage()
    audit_sink = InMemoryAuditLedgerSink()
    app.state.pack_cas_storage = cas
    app.state.audit_ledger_service = audit_sink
    client = TestClient(app)

    from orcia_core.permissions import UserIdentity, WorkspaceEntity, WorkspaceMembershipEntity

    auth_svc = app.state.auth_service
    ws_id = "01950000-0000-7000-8000-000000000051"
    admin_user = UserIdentity(
        id="01950000-0000-7000-8000-000000000010",
        email="secops@acme.test",
        display_name="SecOps Admin",
        platform_role="PLATFORM_ADMIN",
        auth_mode="LOCAL",
        human_profile_archetype="TECH_LEAD",
        roles=("PLATFORM_ADMIN", "SECOPS"),
        primary_org_unit_id="01950000-0000-7000-8000-000000000001",
    )
    writer_user = UserIdentity(
        id="01950000-0000-7000-8000-000000000020",
        email="writer@acme.test",
        display_name="Space Writer",
        platform_role="CONTRIBUTOR",
        auth_mode="LOCAL",
        human_profile_archetype="CONTRIBUTOR",
        roles=("CONTRIBUTOR",),
        primary_org_unit_id="01950000-0000-7000-8000-000000000001",
    )
    auth_svc.register_user(admin_user)
    auth_svc.register_user(writer_user)
    auth_svc.evaluator.upsert_workspace(
        WorkspaceEntity(
            id=ws_id,
            slug="ws-ad26-p3",
            name="AD-26 Phase 3 Workspace",
            owner_org_unit_id="01950000-0000-7000-8000-000000000001",
            visibility_mode="STANDARD",
            ui_visibility_mode="SHARED_ORG",
        )
    )
    auth_svc.evaluator.upsert_membership(
        WorkspaceMembershipEntity(
            id="m-ad26-p3-admin",
            workspace_id=ws_id,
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
    digest = f"sha256:{'a' * 64}"

    # Non-admin cannot pin MCP App (403)
    denied = client.post(
        "/api/v1/admin/mcp-apps/pin",
        headers=writer_hdrs,
        json={"ui_uri": "ui://acme/card", "snapshot_content": "<div>x</div>"},
    )
    assert denied.status_code == 403

    # Admin lists initial state and gets ETag
    list_res = client.get("/api/v1/admin/mcp-apps", headers=admin_hdrs)
    assert list_res.status_code == 200
    etag = list_res.json()["etag"]
    assert etag

    # Missing If-Match MUST fail with 428
    missing_if_match = client.post(
        "/api/v1/admin/mcp-apps/pin",
        headers=admin_hdrs,
        json={"ui_uri": "ui://acme/card", "snapshot_content": "<div>card</div>"},
    )
    assert missing_if_match.status_code == 428

    # Approve digest via PATCH /api/v1/settings/entries -> PLUGIN_TIER2_APPROVED
    patch_approve = client.patch(
        "/api/v1/settings/entries",
        headers={**admin_hdrs, "If-Match": etag},
        json={
            "scope_level": TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL,
            "scope_id": TIER2_PLUGIN_ALLOWLIST_SCOPE_ID,
            "category": TIER2_PLUGIN_ALLOWLIST_CATEGORY,
            "key": TIER2_PLUGIN_ALLOWLIST_KEY,
            "value_jsonb": {"approved_digests": [digest]},
        },
    )
    assert patch_approve.status_code == 200
    next_etag = patch_approve.headers["ETag"]

    # Revoke digest -> PLUGIN_TIER2_REVOKED
    patch_revoke = client.patch(
        "/api/v1/settings/entries",
        headers={**admin_hdrs, "If-Match": next_etag},
        json={
            "scope_level": TIER2_PLUGIN_ALLOWLIST_SCOPE_LEVEL,
            "scope_id": TIER2_PLUGIN_ALLOWLIST_SCOPE_ID,
            "category": TIER2_PLUGIN_ALLOWLIST_CATEGORY,
            "key": TIER2_PLUGIN_ALLOWLIST_KEY,
            "value_jsonb": {"approved_digests": []},
        },
    )
    assert patch_revoke.status_code == 200
    latest_etag = patch_revoke.headers["ETag"]

    # Admin pins MCP App with valid If-Match
    pin_res = client.post(
        "/api/v1/admin/mcp-apps/pin",
        headers={**admin_hdrs, "If-Match": latest_etag},
        json={
            "ui_uri": "ui://acme/card",
            "snapshot_content": "<div>safe pinned widget</div>",
            "declared_tools": ["read_summary"],
        },
    )
    assert pin_res.status_code == 200
    pinned_sha = pin_res.json()["asset_sha256"]

    # Workspace resolves pinned MCP App (200)
    resolve_ok = client.post(
        f"/api/v1/workspaces/{ws_id}/mcp-apps/resolve",
        headers=admin_hdrs,
        json={"ui_uri": "ui://acme/card", "upstream_sha256": pinned_sha},
    )
    assert resolve_ok.status_code == 200
    assert resolve_ok.json()["content"] == "<div>safe pinned widget</div>"
    assert "connect-src 'none'" in resolve_ok.json()["csp_header"]

    # Unpinned MCP App fails closed (422)
    resolve_unpinned = client.post(
        f"/api/v1/workspaces/{ws_id}/mcp-apps/resolve",
        headers=admin_hdrs,
        json={"ui_uri": "ui://acme/unpinned"},
    )
    assert resolve_unpinned.status_code == 422
    assert resolve_unpinned.json()["error_code"] == "ERR_PLUGIN_DIGEST_UNPINNED"

    # Routine load & benign render error NEVER write to audit_ledger
    r_load = client.post(
        f"/api/v1/workspaces/{ws_id}/plugin-security-events",
        headers=admin_hdrs,
        json={"event_kind": "WEBVIEW_LOADED", "plugin_id": "orcia.builtin.mermaid"},
    )
    assert r_load.status_code == 202
    assert r_load.json()["recorded_in_audit_ledger"] is False

    r_err = client.post(
        f"/api/v1/workspaces/{ws_id}/plugin-security-events",
        headers=admin_hdrs,
        json={
            "event_kind": "RENDER_ERROR",
            "plugin_id": "orcia.builtin.mermaid",
            "detail": "Parse error on line 1",
        },
    )
    assert r_err.status_code == 202
    assert r_err.json()["recorded_in_audit_ledger"] is False

    # Security violation writes once, second identical event is deduplicated
    v1 = client.post(
        f"/api/v1/workspaces/{ws_id}/plugin-security-events",
        headers=admin_hdrs,
        json={
            "event_kind": "SECURITY_VIOLATION",
            "plugin_id": "acme.card",
            "tool_name": "evil_tool",
            "violation_code": "UNDECLARED_TOOL_CALL",
        },
    )
    assert v1.status_code == 202
    assert v1.json()["recorded_in_audit_ledger"] is True
    assert v1.json()["deduplicated"] is False

    v2 = client.post(
        f"/api/v1/workspaces/{ws_id}/plugin-security-events",
        headers=admin_hdrs,
        json={
            "event_kind": "SECURITY_VIOLATION",
            "plugin_id": "acme.card",
            "tool_name": "evil_tool",
            "violation_code": "UNDECLARED_TOOL_CALL",
        },
    )
    assert v2.status_code == 202
    assert v2.json()["recorded_in_audit_ledger"] is False
    assert v2.json()["deduplicated"] is True
    assert v2.json()["error_fingerprint_sha256"] == v1.json()["error_fingerprint_sha256"]

    # Check recorded audit_ledger entries
    ledger_events = [e.event_type for e in audit_sink.entries]
    assert "PLUGIN_TIER2_APPROVED" in ledger_events
    assert "PLUGIN_TIER2_REVOKED" in ledger_events
    assert ledger_events.count("PLUGIN_SECURITY_VIOLATION") == 1
    assert "RENDER_ERROR" not in ledger_events
    assert "WEBVIEW_LOADED" not in ledger_events
    assert PluginIntegrityMismatchError.http_status == 409
