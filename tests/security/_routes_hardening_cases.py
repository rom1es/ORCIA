"""18-route authorized and IDOR test vector builders (`ACTION_ITEM-32.1`, <= 200 LOC)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from uuid_utils import uuid7

from orcia_core.bootstrap.orchestration_seeds import DEFAULT_ROOT_WORKFLOW_YAML

if TYPE_CHECKING:
    from tests.security._routes_hardening_fixtures import HardenedCtx

DS_UUID = "0195f321-0000-7000-8000-000000000555"
VALID_WF_YAML = DEFAULT_ROOT_WORKFLOW_YAML


def build_route_cases(
    c: HardenedCtx, mapping_id: str
) -> list[tuple[str, str, str, dict[str, Any] | None]]:
    """Return all 18 `(id, method, url, body)` test cases."""
    ch = "/steps/delegate-remediation-subworkflow/challenge/preview"
    ch_b = {
        "target_upstream_step_key": "frame-architecture-intent",
        "challenged_section_key": "fx_rate_guarantee_rule",
        "challenge_reason": "Security hardening preview challenge test reason.",
    }
    wh_j = {
        "webhook_event": "jira:issue_updated",
        "issue_key": "PAYBUILD-1",
        "new_status": "Done",
        "workspace_id": c.ws_a,
        "run_id": c.run_a,
        "step_execution_id": str(uuid7()),
    }
    wf = "db://orcia/catalog/payment-delivery-workflow@v1.2.0"
    u_mcp = "https://mcp.example.com/sse"
    st_ok = {
        "workspace_id": c.ws_a,
        "run_id": c.run_a,
        "step_execution_id": str(uuid7()),
        "project_alias": "jira:product",
        "action_type": "create_issue",
        "summary": "Ok",
    }
    tpl = {
        "template_key": "tpl-sec-32-1",
        "variables": {"project_name": "P", "jira_key": "PAY-1"},
        "workspace_id": c.ws_a,
    }
    ing = {
        "actor_persona": "karim",
        "workspace_id": c.ws_a,
        "uri": "confluence://ORCIA/pages/sec",
        "title": "Sec",
        "raw_extracted_text": "Clean architectural document.",
    }
    return [
        ("r01", "GET", f"/api/v1/settings/ai-models/mappings/{mapping_id}/delete-impact", None),
        ("r02", "GET", f"/api/v1/orchestration/runs/{c.run_a}/blackboard", None),
        (
            "r03",
            "POST",
            "/api/v1/orchestration/runs/steps/hydrate",
            {"run_id": c.run_a, "step_key": "frame-architecture-intent"},
        ),
        (
            "r04",
            "POST",
            "/api/v1/catalog/workflows/resolve-effective",
            {"workflow_uri": wf, "workspace_id": c.ws_a},
        ),
        ("r05", "POST", f"/api/v1/orchestration/runs/{c.run_a}{ch}", ch_b),
        (
            "r06",
            "POST",
            f"/api/v1/webhooks/datasources/{DS_UUID}",
            {"delivery_key": "d-1", "remote_fingerprint_sha256": "a" * 64},
        ),
        ("r07", "GET", f"/api/v1/gates/evaluations?run_id={c.run_a}", None),
        ("r08", "GET", f"/api/v1/gates/human/evaluations?workspace_id={c.ws_a}", None),
        (
            "r09",
            "POST",
            "/api/v1/mcp/call",
            {"tool_name": "ontology.query", "workspace_id": c.ws_a, "arguments": {"query": "x"}},
        ),
        ("r10", "POST", "/api/v1/webhooks/jira/issue-updated", wh_j),
        ("r11", "GET", f"/api/v1/jira/actions/staged?workspace_id={c.ws_a}", None),
        (
            "r12",
            "POST",
            "/api/v1/jira/jql/search",
            {"workspace_id": c.ws_a, "project_alias": "jira:product", "jql": "project = PAYBUILD"},
        ),
        ("r13", "POST", "/api/v1/jira/actions/stage", st_ok),
        (
            "r14",
            "POST",
            "/api/v1/settings/connectors/test-and-discover",
            {
                "protocol": "MCP_STREAMABLE_HTTP_SSE",
                "endpoint_url": u_mcp,
                "identity_mode": "SECRET_REF",
            },
        ),
        ("r15", "POST", "/api/v1/orchestration/templates/compile", tpl),
        (
            "r16",
            "POST",
            "/api/v1/orchestration/workflows/validate",
            {"raw_manifest": VALID_WF_YAML, "workspace_id": c.ws_a},
        ),
        ("r17", "GET", "/api/v1/help/resolve?route=/finops&pack=core&lang=fr", None),
        ("r18", "POST", "/api/v1/settings/connectors/ingest", ing),
    ]


def build_idor_cases(
    c: HardenedCtx, mapping_id: str
) -> list[tuple[str, str, dict[str, Any] | None]]:
    """Return cross-tenant IDOR & non-admin RBAC probes expected to fail with 403."""
    ch = "/steps/delegate-remediation-subworkflow/challenge/preview"
    wf = "db://orcia/catalog/payment-delivery-workflow@v1.2.0"
    u_mcp = "https://mcp.example.com/sse"
    st_b = {
        "workspace_id": c.ws_b,
        "run_id": c.run_b,
        "step_execution_id": str(uuid7()),
        "project_alias": "jira:product",
        "action_type": "create_issue",
        "summary": "IDOR",
    }
    return [
        ("GET", f"/api/v1/settings/ai-models/mappings/{mapping_id}/delete-impact", None),
        (
            "POST",
            "/api/v1/settings/connectors/test-and-discover",
            {"protocol": "MCP_STREAMABLE_HTTP_SSE", "endpoint_url": u_mcp},
        ),
        ("GET", f"/api/v1/orchestration/runs/{c.run_b}/blackboard", None),
        (
            "POST",
            "/api/v1/orchestration/runs/steps/hydrate",
            {"run_id": c.run_b, "step_key": "frame-architecture-intent"},
        ),
        (
            "POST",
            "/api/v1/catalog/workflows/resolve-effective",
            {"workflow_uri": wf, "workspace_id": c.ws_b},
        ),
        (
            "POST",
            f"/api/v1/orchestration/runs/{c.run_b}{ch}",
            {
                "target_upstream_step_key": "frame-architecture-intent",
                "challenge_reason": "Cross-tenant challenge.",
            },
        ),
        ("GET", f"/api/v1/gates/evaluations?run_id={c.run_b}", None),
        ("GET", f"/api/v1/gates/human/evaluations?workspace_id={c.ws_b}", None),
        (
            "POST",
            "/api/v1/mcp/call",
            {"tool_name": "ontology.query", "workspace_id": c.ws_b, "arguments": {"query": "x"}},
        ),
        (
            "POST",
            "/api/v1/mcp/call",
            {
                "tool_name": "ontology.query",
                "workspace_id": c.ws_a,
                "arguments": {"run_id": c.run_b},
            },
        ),
        ("GET", f"/api/v1/jira/actions/staged?workspace_id={c.ws_b}", None),
        (
            "POST",
            "/api/v1/jira/jql/search",
            {"workspace_id": c.ws_b, "project_alias": "jira:product", "jql": "project = PAY"},
        ),
        ("POST", "/api/v1/jira/actions/stage", st_b),
        ("POST", "/api/v1/jira/actions/stage", {**st_b, "workspace_id": c.ws_a}),
        (
            "POST",
            "/api/v1/orchestration/templates/compile",
            {
                "template_key": "tpl-architecture-decision-record",
                "variables": {"project_name": "P", "jira_key": "PAY-1"},
                "workspace_id": c.ws_b,
            },
        ),
        (
            "POST",
            "/api/v1/orchestration/workflows/validate",
            {"raw_manifest": VALID_WF_YAML, "workspace_id": c.ws_b},
        ),
        (
            "POST",
            "/api/v1/settings/connectors/ingest",
            {
                "actor_persona": "karim",
                "workspace_id": c.ws_b,
                "uri": "confluence://ORCIA/pages/b",
                "title": "B",
                "raw_extracted_text": "IDOR.",
            },
        ),
    ]
