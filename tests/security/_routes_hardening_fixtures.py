"""Shared app & tenant fixtures (`ACTION_ITEM-32.1`, <= 200 LOC)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from uuid_utils import uuid7

from orcia_api.dependencies.core_and_lifespan import initialize_app_services
from orcia_api.dependencies.jira_and_mcp import get_jira_staged_action_service
from orcia_api.main import create_app
from orcia_core.gates.models import DeterministicGateInput
from orcia_core.permissions import (
    OrgUnitNode,
    UserIdentity,
    WorkspaceEntity,
    WorkspaceMembershipEntity,
)

DS_WH_SECRET = "sec-32-1-ds-wh-secret"  # pragma: allowlist secret
JIRA_WH_SECRET = "sec-32-1-jira-wh-secret"  # pragma: allowlist secret


@dataclass
class HardenedCtx:
    """In-memory hardened FastAPI app + dual-tenant test fixtures."""

    app: FastAPI
    ws_a: str
    ws_b: str
    run_a: str
    run_b: str
    tokens: dict[str, str]


async def build_hardened_ctx(monkeypatch: pytest.MonkeyPatch) -> HardenedCtx:
    """Initialize app with isolated tenants `ws_a` (STANDARD) & `ws_b` (CONFIDENTIAL_RESTRICTED)."""
    monkeypatch.setenv("ORCIA_ENV_FILE", "/nonexistent/.env")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("ORCIA_ENABLE_PG_SESSION_MAKER", raising=False)
    for k, v in (
        ("ORCIA_USE_CASSETTE_LLM", "true"),
        ("ORCIA_JWT_SIGNING_SECRET", "sec-32-1-jwt-secret-key-0001"),
        ("ORCIA_JIRA_WEBHOOK_SECRET", JIRA_WH_SECRET),
        ("ORCIA_DEFAULT_WEBHOOK_SECRET", DS_WH_SECRET),
    ):
        monkeypatch.setenv(k, v)
    app = create_app()
    initialize_app_services(app)
    auth = app.state.auth_service
    auth.allow_persona_impersonation = False
    ou_g = "0192c4e0-0000-7000-8000-000000000001"
    ou_a = "0192c4e0-0000-7000-8000-000000009001"
    ou_b = "0192c4e0-0000-7000-8000-000000009002"
    ws_a = "0192c4e0-0000-7000-8000-000000009101"
    ws_b = "0192c4e0-0000-7000-8000-000000009102"
    auth.evaluator.replace_org_units(
        (
            OrgUnitNode(id=ou_g, slug="global", name="Global", unit_type="GLOBAL"),
            OrgUnitNode(id=ou_a, slug="alpha", name="Alpha", unit_type="TEAM", parent_id=ou_g),
            OrgUnitNode(id=ou_b, slug="beta", name="Beta", unit_type="TEAM", parent_id=ou_g),
        )
    )
    auth.evaluator.upsert_workspace(
        WorkspaceEntity(id=ws_a, slug="ws-alpha", name="WS Alpha", owner_org_unit_id=ou_a)
    )
    auth.evaluator.upsert_workspace(
        WorkspaceEntity(
            id=ws_b,
            slug="ws-beta",
            name="WS Beta",
            owner_org_unit_id=ou_b,
            visibility_mode="CONFIDENTIAL_RESTRICTED",
        )
    )
    specs = {
        "admin": ("0195f321-0000-7000-8000-000000000001", "adm@sec.test", "PLATFORM_ADMIN", ou_a),
        "alpha": ("0195f321-0000-7000-8000-000000000002", "alpha@sec.test", "ARCHITECT", ou_a),
        "obs": ("0195f321-0000-7000-8000-000000000003", "obs@sec.test", "OBSERVER", ou_a),
        "dir": ("0195f321-0000-7000-8000-000000000004", "dir@sec.test", "BU_DIRECTOR", ou_a),
        "beta": ("0195f321-0000-7000-8000-000000000005", "beta@sec.test", "ARCHITECT", ou_b),
        "secops": ("0195f321-0000-7000-8000-000000000006", "secops@sec.test", "SECOPS", ou_a),
        "team_lead": ("0195f321-0000-7000-8000-000000000007", "tl@sec.test", "TEAM_LEAD", ou_a),
        "bu_lead": ("0195f321-0000-7000-8000-000000000008", "bl@sec.test", "BU_LEAD", ou_a),
    }
    users: dict[str, UserIdentity] = {}
    tokens: dict[str, str] = {}
    for k, (uid, email, role, ou) in specs.items():
        u = UserIdentity(
            id=uid,
            email=email,
            display_name=role,
            auth_mode="LOCAL",
            human_profile_archetype=role,  # type: ignore[arg-type]
            platform_role=role,  # type: ignore[arg-type]
            primary_org_unit_id=ou,
            roles=(role,),
        )
        users[k] = u
        auth.register_user(u)
        tokens[k] = auth.jwt_manager.issue_token_pair(
            user_id=u.id,
            email=u.email,
            role=u.platform_role,
            org_unit_id=u.primary_org_unit_id,
            archetype=u.human_profile_archetype,
            auth_mode=u.auth_mode,
        ).access_token
    auth.evaluator.upsert_membership(
        WorkspaceMembershipEntity(
            id=str(uuid7()),
            workspace_id=ws_b,
            role="ARCHITECT",
            access_mode="CONTRIBUTOR_ACTION_REQUIRED",
            user_id=users["beta"].id,
        )
    )
    orch = app.state.orchestration_service
    base_tpl = orch._templates_by_key["tpl-architecture-decision-record"]
    orch._templates_by_key["tpl-sec-32-1"] = replace(
        base_tpl,
        template_key="tpl-sec-32-1",
        sections=(replace(base_tpl.sections[0], ontology_concept_term=None),),
    )
    wf_uri = "orcia://workflows/claims-engineering-delivery"
    run_a = orch.instantiate_workflow_run(users["alpha"], workflow_uri=wf_uri, workspace_id=ws_a)
    run_b = orch.instantiate_workflow_run(users["beta"], workflow_uri=wf_uri, workspace_id=ws_b)
    orch.engine.initialize_run_steps(run_a, orch.engine._get_workflow(wf_uri))
    orch.engine.initialize_run_steps(run_b, orch.engine._get_workflow(wf_uri))
    await orch.engine.execute_step_async(
        users["alpha"], run_id=run_a.id, step_key="frame-architecture-intent"
    )
    await orch.engine.execute_step_async(
        users["beta"], run_id=run_b.id, step_key="frame-architecture-intent"
    )
    boot = app.state.bootstrap_service
    jira = get_jira_staged_action_service(SimpleNamespace(app=app))  # type: ignore[arg-type]
    for ws, rid in ((ws_a, run_a.id), (ws_b, run_b.id)):
        boot.gate_service.evaluate_deterministic_gate(
            DeterministicGateInput(
                workspace_id=ws,
                run_id=rid,
                step_execution_id=str(uuid7()),
                step_key="frame-architecture-intent",
                artifact_payload={"artifact": "ok"},
                required_sections=("artifact",),
            )
        )
        boot.gate_service.human_service.evaluate_human_gate(
            workspace_id=ws,
            run_id=rid,
            step_execution_id=str(uuid7()),
            step_key="frame-architecture-intent",
            policy="mandatory_full",
            artifact_payload={"artifact": "ok"},
            deterministic_status="PASS",
        )
        await jira.stage_action_async(
            workspace_id=ws,
            run_id=rid,
            step_execution_id=str(uuid7()),
            project_alias="jira:product",
            action_type="create_issue",
            summary="Sec item",
            staged_by=users["alpha"].id,
        )
    return HardenedCtx(app=app, ws_a=ws_a, ws_b=ws_b, run_a=run_a.id, run_b=run_b.id, tokens=tokens)
