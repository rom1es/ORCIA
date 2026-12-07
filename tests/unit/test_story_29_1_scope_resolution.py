"""Story 29.1 unit tests: multi-workspace autonomous runs & FinOps guards."""

from __future__ import annotations

from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from starlette.requests import Request

from orcia_api.routers._finops_auth_guards import (
    enforce_audit_read_access,
    enforce_scope_level_mutation,
    resolve_workspace_canonical_scope_path,
)
from orcia_api.routers._finops_scope_guards import (
    resolve_finops_read_scope,
    resolve_workflow_def_workspace_server_side,
    sync_evaluator_topology_from_pg,
    user_governs_org_unit,
    validate_uuid,
)
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.orchestration.autonomous_supervision import (  # type: ignore[attr-defined]
    AutonomousSupervisionService,
    PostHocAuditService,
)
from orcia_core.permissions import (
    OrgUnitNode,
    UserIdentity,
    WorkspaceEntity,
    WorkspaceMembershipEntity,
    build_default_auth_and_org_service,
)
from orcia_core.permissions.errors import ResourceNotFoundError, ScopeAccessDeniedError
from orcia_kernel.errors import ValidationDomainError


def _make_request(
    *,
    path: str = "/api/v1/test",
    headers: dict[str, str] | None = None,
    auth_svc: Any = None,
    db_engine: Any = None,
    http_client: Any = None,
) -> Request:
    raw_headers = [
        (k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in (headers or {}).items()
    ]
    app = SimpleNamespace(
        state=SimpleNamespace(
            auth_service=auth_svc or build_default_auth_and_org_service(),
            db_engine=db_engine,
            http_client=http_client,
        )
    )
    return Request(
        {"type": "http", "method": "GET", "path": path, "headers": raw_headers, "app": app}
    )


@pytest.mark.asyncio
async def test_autonomous_supervision_service_lists_across_authorized_workspaces() -> None:
    svc = AutonomousSupervisionService()
    ws_a = new_uuid7_str()
    ws_b = new_uuid7_str()
    ws_c = new_uuid7_str()

    await svc.register_autonomous_run(
        run_id=new_uuid7_str(),
        workspace_id=ws_a,
        workflow_id="orcia://workflows/wf-a",
        contract_id=new_uuid7_str(),
        status="RUNNING",
    )
    await svc.register_autonomous_run(
        run_id=new_uuid7_str(),
        workspace_id=ws_b,
        workflow_id="orcia://workflows/wf-b",
        contract_id=new_uuid7_str(),
        status="COMMITTED_AUTONOMOUS",
    )
    await svc.register_autonomous_run(
        run_id=new_uuid7_str(),
        workspace_id=ws_c,
        workflow_id="orcia://workflows/wf-c",
        contract_id=new_uuid7_str(),
        status="RUNNING",
    )

    items = await svc.list_autonomous_runs_for_workspaces(workspace_ids=(ws_a, ws_b))
    assert {item.workspace_id for item in items} == {ws_a, ws_b}
    assert await svc.list_autonomous_runs_for_workspaces(workspace_ids=()) == []


@pytest.mark.asyncio
async def test_get_autonomous_runs_endpoint_aggregates_authorized_workspaces(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    app = seeded_test_app
    async with app.router.lifespan_context(app):
        auth_svc = app.state.auth_service
        bu_id = new_uuid7_str()
        team_a_id = new_uuid7_str()
        team_b_id = new_uuid7_str()
        ws_a = new_uuid7_str()
        ws_b = new_uuid7_str()
        ws_priv_other = new_uuid7_str()
        user_lead_id = new_uuid7_str()
        user_other_id = new_uuid7_str()

        auth_svc.evaluator.upsert_org_unit(
            OrgUnitNode(id=bu_id, slug="bu-1", name="BU 1", unit_type="BU", parent_id=None)
        )
        auth_svc.evaluator.upsert_org_unit(
            OrgUnitNode(
                id=team_a_id,
                slug="team-a",
                name="Team A",
                unit_type="TEAM",
                parent_id=bu_id,
                lead_user_ids=(user_lead_id,),
            )
        )
        auth_svc.evaluator.upsert_org_unit(
            OrgUnitNode(
                id=team_b_id, slug="team-b", name="Team B", unit_type="TEAM", parent_id=bu_id
            )
        )
        auth_svc.evaluator.upsert_workspace(
            WorkspaceEntity(
                id=ws_a,
                slug="ws-a",
                name="WS A",
                owner_org_unit_id=team_a_id,
                visibility_mode="STANDARD",
            )
        )
        auth_svc.evaluator.upsert_workspace(
            WorkspaceEntity(
                id=ws_b,
                slug="ws-b",
                name="WS B",
                owner_org_unit_id=team_b_id,
                visibility_mode="STANDARD",
            )
        )
        auth_svc.evaluator.upsert_workspace(
            WorkspaceEntity(
                id=ws_priv_other,
                slug="ws-priv",
                name="WS Priv",
                owner_org_unit_id=team_a_id,
                visibility_mode="CONFIDENTIAL_RESTRICTED",
                ui_visibility_mode="PRIVATE_USER",
                personal_owner_user_id=user_other_id,
            )
        )
        lead_user = UserIdentity(
            id=user_lead_id,
            email="lead@orcia.test",
            display_name="Lead A",
            auth_mode="LOCAL",
            human_profile_archetype="TECH_LEAD",
            platform_role="TEAM_LEAD",
            primary_org_unit_id=team_a_id,
            roles=("TEAM_LEAD",),
        )
        auth_svc.register_user(lead_user)
        auth_svc.evaluator.upsert_membership(
            WorkspaceMembershipEntity(
                id=new_uuid7_str(),
                workspace_id=ws_a,
                user_id=user_lead_id,
                role="TEAM_LEAD",
                access_mode="CONTRIBUTOR_ACTION_REQUIRED",
            )
        )
        token = auth_svc._issue_for_user(lead_user, "LOCAL", None).access_token

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            init_res = await client.get(
                "/api/v1/autonomous-runs",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert init_res.status_code == 200
            assert init_res.json()["runs"] == []

            sup_svc: AutonomousSupervisionService = app.state.autonomous_supervision_service
            run_a = new_uuid7_str()
            run_b = new_uuid7_str()
            run_priv = new_uuid7_str()
            await sup_svc.register_autonomous_run(
                run_id=run_a,
                workspace_id=ws_a,
                workflow_id="orcia://workflows/wf-a",
                contract_id=new_uuid7_str(),
                status="RUNNING",
            )
            await sup_svc.register_autonomous_run(
                run_id=run_b,
                workspace_id=ws_b,
                workflow_id="orcia://workflows/wf-b",
                contract_id=new_uuid7_str(),
                status="RUNNING",
            )
            await sup_svc.register_autonomous_run(
                run_id=run_priv,
                workspace_id=ws_priv_other,
                workflow_id="orcia://workflows/wf-priv",
                contract_id=new_uuid7_str(),
                status="RUNNING",
            )

            res = await client.get(
                "/api/v1/autonomous-runs",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert res.status_code == 200, res.text
            payload: dict[str, Any] = res.json()
            assert payload["workspace_id"] is None
            run_ids = {r["run_id"] for r in payload["runs"]}
            assert run_a in run_ids
            assert run_b not in run_ids
            assert run_priv not in run_ids

            # Optional scope_id filter works for authorized team UUID and rejects unknown UUID
            res_team = await client.get(
                f"/api/v1/autonomous-runs?scope_id={team_a_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert res_team.status_code == 200
            assert {r["run_id"] for r in res_team.json()["runs"]} == {run_a}

            res_missing = await client.get(
                f"/api/v1/autonomous-runs?scope_id={new_uuid7_str()}",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert res_missing.status_code == 404


@pytest.mark.asyncio
async def test_finops_scope_guard_accepts_role_bearing_team_lead_without_workspaces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "orcia_api.dependencies._topology_sync.get_configured_db_engine",
        lambda _r: None,
    )
    auth_svc = build_default_auth_and_org_service()
    team_id = new_uuid7_str()
    auth_svc.evaluator.upsert_org_unit(
        OrgUnitNode(
            id=team_id, slug="team-empty", name="Team Empty", unit_type="TEAM", parent_id=None
        )
    )
    role_team_lead = UserIdentity(
        id=new_uuid7_str(),
        email="role-lead@orcia.test",
        display_name="Role Lead",
        auth_mode="LOCAL",
        human_profile_archetype="TECH_LEAD",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id=team_id,
        roles=("TEAM_LEAD",),
    )
    auth_svc.register_user(role_team_lead)
    req = _make_request(auth_svc=auth_svc, path="/api/v1/finops/dashboard")

    # Should not fail 403 when user carries TEAM_LEAD in roles even if workspace list is empty
    assert await resolve_finops_read_scope(req, role_team_lead, "GLOBAL", None) == ()
    assert await resolve_finops_read_scope(req, role_team_lead, "TEAM", team_id) == ()

    plain_contrib = UserIdentity(
        id=new_uuid7_str(),
        email="contrib@orcia.test",
        display_name="Contrib",
        auth_mode="LOCAL",
        human_profile_archetype="DEV",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id="",
        roles=("CONTRIBUTOR",),
    )
    with pytest.raises(ScopeAccessDeniedError):
        await resolve_finops_read_scope(req, plain_contrib, "GLOBAL", None)
    with pytest.raises(ResourceNotFoundError):
        await resolve_finops_read_scope(req, role_team_lead, "TEAM", new_uuid7_str())


def test_autonomous_supervision_service_post_hoc_property() -> None:
    default_svc = AutonomousSupervisionService()
    assert isinstance(default_svc.post_hoc_service, PostHocAuditService)

    custom_post_hoc = PostHocAuditService()
    injected_svc = AutonomousSupervisionService(post_hoc_service=custom_post_hoc)
    assert injected_svc.post_hoc_service is custom_post_hoc


class _StubResult:
    def __init__(self, *, scalar_val: Any = None, all_val: list[Any] | None = None) -> None:
        self._scalar = scalar_val
        self._all = all_val or []

    def scalar(self) -> Any:
        return self._scalar

    def all(self) -> list[Any]:
        return self._all

    def mappings(self) -> _StubResult:
        return self


class _StubAuditConn:
    def __init__(self, run_ws_val: str | None, ledger_ws: list[tuple[str | None]]) -> None:
        self._run_ws = run_ws_val
        self._ledger_ws = ledger_ws

    async def execute(self, stmt: Any, _params: dict[str, Any] | None = None) -> _StubResult:
        if "FROM workflow_runs" in str(stmt):
            return _StubResult(scalar_val=self._run_ws)
        return _StubResult(all_val=self._ledger_ws)


class _StubTopologyConn:
    def __init__(self, bu_id: str, root_ou_id: str, ws_priv_id: str, team_id: str) -> None:
        self._ids = (bu_id, root_ou_id, ws_priv_id, team_id)

    async def execute(self, stmt: Any, _params: dict[str, Any] | None = None) -> _StubResult:
        bu_id, root_ou_id, ws_priv_id, team_id = self._ids
        sql = str(stmt)
        if "FROM org_units" in sql:
            return _StubResult(
                all_val=[
                    {
                        "id": bu_id,
                        "slug": "bu-fin",
                        "name": "BU Fin",
                        "unit_type": "BU",
                        "parent_id": root_ou_id,
                        "lead_user_id": None,
                        "lead_user_ids_jsonb": "[]",
                        "member_user_ids_jsonb": "[]",
                    }
                ]
            )
        if "FROM workspaces" in sql:
            return _StubResult(
                all_val=[
                    {
                        "id": ws_priv_id,
                        "slug": "priv-ws",
                        "name": "Private WS",
                        "owner_org_unit_id": team_id,
                        "visibility_mode": "CONFIDENTIAL_RESTRICTED",
                        "settings_jsonb": "{invalid-json",
                    }
                ]
            )
        return _StubResult(all_val=[])


class _StubEngine:
    def __init__(self, conn_factory: Any) -> None:
        self._conn_factory = conn_factory

    @asynccontextmanager
    async def connect(self) -> Any:
        yield self._conn_factory()


@pytest.mark.asyncio
async def test_finops_auth_and_scope_guards_edge_branches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(ValidationDomainError):
        validate_uuid("invalid-uuid", "scope_id")

    monkeypatch.setattr(
        "orcia_api.dependencies._topology_sync.get_configured_db_engine",
        lambda _r: None,
    )
    auth_svc = build_default_auth_and_org_service()
    root_ou_id = "0192c4e0-0000-7000-8000-000000000001"
    auth_svc.evaluator.upsert_org_unit(
        OrgUnitNode(
            id=root_ou_id,
            slug="orcia-root",
            name="ORCIA Root",
            unit_type="ENTERPRISE",
            parent_id=None,
        )
    )
    bu_id = "0195f000-0000-7000-8000-00000000a101"
    team_id = "0195f000-0000-7000-8000-00000000a102"
    ws_priv_id = "0195f000-0000-7000-8000-00000000a103"
    ws_std_id = "0195f000-0000-7000-8000-00000000a104"
    missing_id = "0195f000-0000-7000-8000-00000000a999"

    admin = auth_svc.resolve_user(persona_key="karim")
    contrib = auth_svc.resolve_user(persona_key="nadia")
    bu_lead = UserIdentity(
        id="0195f000-0000-7000-8000-00000000b101",
        email="bu.lead@orcia.io",
        display_name="BU Lead",
        auth_mode="LOCAL",
        human_profile_archetype="BU_DIRECTOR",
        platform_role="BU_LEAD",
        primary_org_unit_id=bu_id,
        roles=("BU_LEAD",),
    )
    auth_svc.register_user(bu_lead)
    auth_svc.evaluator.upsert_org_unit(
        OrgUnitNode(id=bu_id, slug="bu-fin", name="BU Fin", unit_type="BU", parent_id=root_ou_id)
    )
    auth_svc.evaluator.upsert_org_unit(
        OrgUnitNode(
            id=team_id,
            slug="team-fin",
            name="Team Fin",
            unit_type="TEAM",
            parent_id=bu_id,
            lead_user_ids=(contrib.id,),
        )
    )
    auth_svc.evaluator.upsert_workspace(
        WorkspaceEntity(
            id=ws_priv_id,
            slug="priv-ws",
            name="Private WS",
            owner_org_unit_id=team_id,
            visibility_mode="CONFIDENTIAL_RESTRICTED",
            personal_owner_user_id=contrib.id,
            ui_visibility_mode="PRIVATE_USER",
        )
    )
    auth_svc.evaluator.upsert_workspace(
        WorkspaceEntity(
            id=ws_std_id,
            slug="std-ws",
            name="Standard WS",
            owner_org_unit_id=team_id,
            visibility_mode="STANDARD",
        )
    )

    req = _make_request(auth_svc=auth_svc)
    for st, sid, err in (
        ("WORKSPACE", None, ValidationDomainError),
        ("WORKSPACE", missing_id, ResourceNotFoundError),
        ("WORKSPACE", ws_priv_id, ScopeAccessDeniedError),
        ("BU", None, ValidationDomainError),
        ("BU", missing_id, ResourceNotFoundError),
    ):
        with pytest.raises(err):
            await enforce_scope_level_mutation(req, admin, scope_type=st, scope_id=sid)  # type: ignore[arg-type]

    await enforce_scope_level_mutation(req, admin, scope_type="BU", scope_id=bu_id)
    with pytest.raises(ScopeAccessDeniedError):
        await enforce_scope_level_mutation(req, contrib, scope_type="BU", scope_id=bu_id)
    with pytest.raises(ScopeAccessDeniedError):
        await enforce_scope_level_mutation(req, contrib, scope_type="TEAM", scope_id=team_id)
    with pytest.raises(ScopeAccessDeniedError):
        await enforce_scope_level_mutation(req, bu_lead, scope_type="BU", scope_id=root_ou_id)

    assert resolve_workspace_canonical_scope_path(auth_svc, missing_id) == (
        f"org/workspace/{missing_id}"
    )
    assert resolve_workspace_canonical_scope_path(auth_svc, ws_std_id).endswith(
        "/bu-fin/team-fin/std-ws"
    )
    assert user_governs_org_unit(auth_svc, admin, team_id) is True
    assert user_governs_org_unit(auth_svc, bu_lead, bu_id) is True
    assert user_governs_org_unit(auth_svc, bu_lead, team_id) is True
    assert user_governs_org_unit(auth_svc, contrib, team_id) is True
    assert user_governs_org_unit(auth_svc, contrib, root_ou_id) is False

    with pytest.raises(ResourceNotFoundError):
        await enforce_audit_read_access(req, admin, requested_workspace_id=missing_id)
    with pytest.raises(ScopeAccessDeniedError):
        await enforce_audit_read_access(req, admin, requested_workspace_id=ws_priv_id)
    ok_scope = await enforce_audit_read_access(req, admin, requested_workspace_id=ws_std_id)
    assert ok_scope.allowed_workspace_ids == (ws_std_id,)

    run_id = "0195f000-0000-7000-8000-00000000c111"
    for eng, caller in (
        (_StubEngine(lambda: _StubAuditConn(ws_priv_id, [])), admin),
        (_StubEngine(lambda: _StubAuditConn(None, [(None,)])), contrib),
        (_StubEngine(lambda: _StubAuditConn(None, [(ws_priv_id,)])), admin),
    ):
        with pytest.raises(ScopeAccessDeniedError):
            await enforce_audit_read_access(
                _make_request(auth_svc=auth_svc, db_engine=eng), caller, requested_run_id=run_id
            )

    eng_str = _StubEngine(lambda: _StubTopologyConn(bu_id, root_ou_id, ws_priv_id, team_id))
    req_str = _make_request(auth_svc=auth_svc, db_engine=eng_str)
    monkeypatch.setattr(
        "orcia_api.dependencies._topology_sync.get_configured_db_engine", lambda _r: eng_str
    )
    await sync_evaluator_topology_from_pg(req_str, auth_svc)

    class _BrokenEngine:
        def connect(self) -> Any:
            raise RuntimeError("pg down")

    monkeypatch.setattr(
        "orcia_api.dependencies._topology_sync.get_configured_db_engine",
        lambda _r: _BrokenEngine(),
    )
    await sync_evaluator_topology_from_pg(req_str, auth_svc)
    assert await resolve_workflow_def_workspace_server_side(req, missing_id) is None
