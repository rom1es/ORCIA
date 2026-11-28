"""Security tests covering all 18 hardened routes (`ACTION_ITEM-32.1`, <= 300 LOC)."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from tests.security._routes_hardening_cases import (
    DS_UUID,
    VALID_WF_YAML,
    build_idor_cases,
    build_route_cases,
)
from tests.security._routes_hardening_fixtures import (
    DS_WH_SECRET,
    JIRA_WH_SECRET,
    build_hardened_ctx,
)
from uuid_utils import uuid7

from orcia_core.permissions.webhook_security import compute_webhook_hmac_sha256


@pytest.mark.asyncio
async def test_all_18_routes_401_403_observer_and_2xx(monkeypatch: pytest.MonkeyPatch) -> None:
    """Enforce 401 unauth, 403 IDOR/RBAC, 403 ERR_OBSERVER_MODE_READ_ONLY, and 2xx on 18 routes."""
    c = await build_hardened_ctx(monkeypatch)
    ds_ctx = SimpleNamespace(
        datasource_id=DS_UUID,
        workspace_id=c.ws_a,
        source_nature="SOURCE_CODE",
        target_ref="main",
        fingerprint_hash=None,
        webhook_secret_encrypted=None,
        connector_id=None,
        connector_scheme="git",
        connector_base_url="https://git.internal/a.git",
    )
    monkeypatch.setattr(
        "orcia_api.routers.datasource_webhooks.get_datasource_webhook_context_from_postgres18",
        AsyncMock(return_value=ds_ctx),
    )
    monkeypatch.setattr(
        "orcia_api.routers.datasource_webhooks.record_webhook_delivery_and_outbox",
        AsyncMock(return_value=True),
    )
    monkeypatch.setattr(
        "orcia_api.routers.datasource_webhooks.update_datasource_freshness_state",
        AsyncMock(return_value=None),
    )
    h_adm = {"Authorization": f"Bearer {c.tokens['admin']}"}
    h_alp = {"Authorization": f"Bearer {c.tokens['alpha']}"}
    h_obs = {"Authorization": f"Bearer {c.tokens['obs']}"}
    h_dir = {"Authorization": f"Bearer {c.tokens['dir']}"}
    h_hdr_obs = {**h_adm, "X-Orcia-Access-Mode": "READ_ONLY_OBSERVER"}

    async with AsyncClient(transport=ASGITransport(app=c.app), base_url="http://test") as client:
        r_map = await client.post(
            "/api/v1/settings/ai-models/mappings",
            headers=h_adm,
            json={
                "scope_level": "GLOBAL",
                "display_name": "Sec Model",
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
        assert r_map.status_code == 201, r_map.text
        mapping_id = r_map.json()["id"]

        for rid, method, path, body in build_route_cases(c, mapping_id):
            assert (await client.request(method, path, json=body)).status_code == 401
            if rid in {"r06", "r10"}:
                raw = json.dumps(body).encode("utf-8")
                sig = compute_webhook_hmac_sha256(
                    raw, DS_WH_SECRET if rid == "r06" else JIRA_WH_SECRET
                )
                r_ok = await client.post(
                    path,
                    content=raw,
                    headers={"Content-Type": "application/json", "X-Orcia-Webhook-Signature": sig},
                )
                assert r_ok.status_code == 200, f"{rid} -> {r_ok.text}"
            else:
                hdr = h_adm if rid in {"r01", "r14"} else h_alp
                r_ok = await client.request(method, path, headers=hdr, json=body)
                assert 200 <= r_ok.status_code < 300, f"{rid} -> {r_ok.status_code} {r_ok.text}"

            if method == "POST" and rid not in {"r06", "r10"}:
                for obs_hdr in (h_obs, h_dir, h_hdr_obs):
                    r_obs = await client.post(path, headers=obs_hdr, json=body)
                    assert r_obs.status_code == 403, f"{rid} obs -> {r_obs.status_code}"
                    assert r_obs.json()["error_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

        for method, path, body in build_idor_cases(c, mapping_id):
            r_idor = await client.request(method, path, headers=h_alp, json=body)
            assert r_idor.status_code == 403, f"IDOR {method} {path} -> {r_idor.status_code}"

        r_g = await client.get("/api/v1/gates/evaluations", headers=h_alp)
        assert all(e["workspace_id"] != c.ws_b for e in r_g.json()["evaluations"])
        r_hg = await client.get("/api/v1/gates/human/evaluations", headers=h_alp)
        assert all(e["workspace_id"] != c.ws_b for e in r_hg.json()["evaluations"])
        r_js = await client.get("/api/v1/jira/actions/staged", headers=h_alp)
        assert all(a["workspace_id"] != c.ws_b for a in r_js.json()["actions"])

        bad_j = json.dumps(
            {
                "webhook_event": "jira:issue_updated",
                "issue_key": "PAY-1",
                "new_status": "Done",
                "workspace_id": c.ws_a,
                "run_id": c.run_b,
                "step_execution_id": str(uuid7()),
            }
        ).encode()
        r_j403 = await client.post(
            "/api/v1/webhooks/jira/issue-updated",
            content=bad_j,
            headers={
                "Content-Type": "application/json",
                "X-Orcia-Webhook-Signature": compute_webhook_hmac_sha256(bad_j, JIRA_WH_SECRET),
            },
        )
        assert r_j403.status_code == 403
        r_ds401 = await client.post(
            f"/api/v1/webhooks/datasources/{uuid7()}",
            content=b"{}",
            headers={
                "Content-Type": "application/json",
                "X-Orcia-Webhook-Signature": "sha256=" + "0" * 64,
            },
        )
        assert r_ds401.status_code == 401
        r_j401 = await client.post(
            "/api/v1/webhooks/jira/issue-updated",
            content=bad_j,
            headers={
                "Content-Type": "application/json",
                "X-Orcia-Webhook-Signature": "sha256=" + "0" * 64,
            },
        )
        assert r_j401.status_code == 401
        assert r_j401.json()["error_code"] == "ERR_WEBHOOK_SIGNATURE_INVALID"

        # Route #14: SECOPS allowed (200), TEAM_LEAD & BU_LEAD rejected (403)
        bench_body = {
            "protocol": "MCP_STREAMABLE_HTTP_SSE",
            "endpoint_url": "https://mcp.example.com/sse",
        }
        r_sec = await client.post(
            "/api/v1/settings/connectors/test-and-discover",
            headers={"Authorization": f"Bearer {c.tokens['secops']}"},
            json=bench_body,
        )
        assert r_sec.status_code == 200
        for role_k in ("team_lead", "bu_lead"):
            r_deny = await client.post(
                "/api/v1/settings/connectors/test-and-discover",
                headers={"Authorization": f"Bearer {c.tokens[role_k]}"},
                json=bench_body,
            )
            assert r_deny.status_code == 403

        # Route #16 with workspace_id=None: valid for alpha (200), observer rejected (403)
        r_val_ok = await client.post(
            "/api/v1/orchestration/workflows/validate",
            headers=h_alp,
            json={"raw_manifest": VALID_WF_YAML},
        )
        assert r_val_ok.status_code == 200
        for obs_hdr in (h_obs, h_dir):
            r_v_obs = await client.post(
                "/api/v1/orchestration/workflows/validate",
                headers=obs_hdr,
                json={"raw_manifest": VALID_WF_YAML},
            )
            assert r_v_obs.status_code == 403
            assert r_v_obs.json()["error_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

        # Route #18: strict Bearer-only (no fallback to payload.actor_persona even if flag is on)
        orig_imp = c.app.state.auth_service.allow_persona_impersonation
        c.app.state.auth_service.allow_persona_impersonation = True
        try:
            r_ing_no_bearer = await client.post(
                "/api/v1/settings/connectors/ingest",
                json={
                    "workspace_id": c.ws_a,
                    "uri": "doc://sec/no-bearer.md",
                    "title": "No Bearer",
                    "raw_extracted_text": "hello",
                    "actor_persona": "karim",
                },
            )
            assert r_ing_no_bearer.status_code == 401
        finally:
            c.app.state.auth_service.allow_persona_impersonation = orig_imp

        # Route #10: fail-closed 401 when both Jira & default webhook secrets are unset or empty
        valid_sig_j = compute_webhook_hmac_sha256(bad_j, JIRA_WH_SECRET)
        monkeypatch.delenv("ORCIA_JIRA_WEBHOOK_SECRET", raising=False)
        monkeypatch.delenv("ORCIA_DEFAULT_WEBHOOK_SECRET", raising=False)
        r_j_unset = await client.post(
            "/api/v1/webhooks/jira/issue-updated",
            content=bad_j,
            headers={"Content-Type": "application/json", "X-Orcia-Webhook-Signature": valid_sig_j},
        )
        assert r_j_unset.status_code == 401
        assert r_j_unset.json()["error_code"] == "ERR_WEBHOOK_SIGNATURE_INVALID"
        monkeypatch.setenv("ORCIA_JIRA_WEBHOOK_SECRET", "")
        monkeypatch.setenv("ORCIA_DEFAULT_WEBHOOK_SECRET", "")
        r_j_empty = await client.post(
            "/api/v1/webhooks/jira/issue-updated",
            content=bad_j,
            headers={"Content-Type": "application/json", "X-Orcia-Webhook-Signature": valid_sig_j},
        )
        assert r_j_empty.status_code == 401
        assert r_j_empty.json()["error_code"] == "ERR_WEBHOOK_SIGNATURE_INVALID"
