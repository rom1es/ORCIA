"""Unit tests for `BoundedWorkflowRunState.workspace_id` and run rehydration."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient
from tests.unit.fakes.workflows_seed import create_seeded_test_app

from orcia_api.routers import _workflows_pending_runs
from orcia_api.routers._workflows_run_state_helpers import (
    load_or_rehydrate_run_state,
    persist_workflow_v2_run_state,
)
from orcia_connectors.bounded_workflow_models import BoundedWorkflowRunState
from orcia_core.agents._internal.dispatcher_helpers import UnifiedProcessRunResult
from orcia_core.permissions import OrgUnitNode, WorkspaceEntity, WorkspaceMembershipEntity
from orcia_core.workflows import SqlWorkflowV2RunsStore
from orcia_core.workflows.schemas_v2 import (
    ExecutionMode,
    ProcessOrchestrationType,
    WorkflowDefinitionV2,
)

WS_ID = "0195f000-0000-7000-8000-00000000032b"
ORG_ID = "0195f000-0000-7000-8000-00000000032a"


def _make_workflow(wf_id: str = "wf-ws-hydrate") -> WorkflowDefinitionV2:
    return WorkflowDefinitionV2(
        id=wf_id,
        slug=wf_id,
        title="Workspace Hydration WF",
        pack_id="custom",
        orchestration_type=ProcessOrchestrationType.DETERMINISTIC_DBOS,
        execution_mode=ExecutionMode.NATIVE_ORCIA,
    )


def _make_run_state(
    *,
    run_id: str = "run-ws-unit-1",
    workspace_id: str | None = None,
    status: str = "WAITING_FINAL_ANCHOR",
) -> BoundedWorkflowRunState:
    return BoundedWorkflowRunState(
        run_id=run_id,
        workspace_id=workspace_id,
        workflow_id="wf-ws-hydrate",
        workflow_slug="wf-ws-hydrate",
        workflow_version="1.0.0",
        execution_mode=ExecutionMode.NATIVE_ORCIA,
        status=status,  # type: ignore[arg-type]
    )


@pytest.mark.story("33.2b")
def test_bounded_workflow_run_state_default_and_round_trip() -> None:
    """`BoundedWorkflowRunState.workspace_id` defaults to `None` and survives JSON round-trip."""
    default_state = _make_run_state()
    assert default_state.workspace_id is None

    scoped_state = _make_run_state(workspace_id=WS_ID)
    dumped = scoped_state.model_dump(mode="json")
    assert dumped["workspace_id"] == WS_ID

    rehydrated = BoundedWorkflowRunState.model_validate(dumped)
    assert rehydrated.workspace_id == WS_ID


@pytest.mark.story("33.2b")
@pytest.mark.asyncio
async def test_persist_and_load_or_rehydrate_run_state_preserves_workspace_id() -> None:
    """Both RAM cache and PG18/SQL rehydration branches preserve `workspace_id`."""
    wf = _make_workflow()
    sql_runs = SqlWorkflowV2RunsStore(session_maker=None)
    state = _make_run_state(run_id="run-rehydrate-ws", workspace_id=None)

    await persist_workflow_v2_run_state(
        sql_runs,
        run_state=state,
        workflow=wf,
        workspace_id=WS_ID,
    )
    assert state.workspace_id == WS_ID

    # Cold PG18/SQL rehydration branch (empty RAM cache)
    cold_runs_store: dict[str, BoundedWorkflowRunState] = {}
    restored, restored_ws_id = await load_or_rehydrate_run_state(
        cold_runs_store,
        sql_runs,
        "run-rehydrate-ws",
    )
    assert restored is not None
    assert restored_ws_id == WS_ID
    assert restored.workspace_id == WS_ID

    # Warm RAM cache branch without `runs_store.workspaces` metadata
    warm_runs_store: dict[str, BoundedWorkflowRunState] = {
        "run-rehydrate-ws": _make_run_state(run_id="run-rehydrate-ws", workspace_id=None),
    }
    warm_state, warm_ws_id = await load_or_rehydrate_run_state(
        warm_runs_store,
        sql_runs,
        "run-rehydrate-ws",
    )
    assert warm_state is not None
    assert warm_ws_id == WS_ID
    assert warm_state.workspace_id == WS_ID


def _setup_scoped_workflow_client(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Any, TestClient, WorkflowDefinitionV2, str]:
    """Build a seeded `TestClient` with an isolated workspace + `TEAM_LEAD` member."""
    monkeypatch.setenv("ORCIA_ENV_FILE", "/nonexistent/.env")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("ORCIA_ENABLE_PG_SESSION_MAKER", raising=False)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    monkeypatch.setenv("ORCIA_ENV", "local")
    app = create_seeded_test_app()
    auth_svc = app.state.auth_service
    default_user = auth_svc.resolve_user()
    auth_svc.evaluator.upsert_org_unit(
        OrgUnitNode(id=ORG_ID, slug="root-332b", name="Root 33.2b", unit_type="ENTERPRISE")
    )
    auth_svc.evaluator.upsert_workspace(
        WorkspaceEntity(
            id=WS_ID,
            slug="ws-332b",
            name="Workspace 33.2b",
            owner_org_unit_id=ORG_ID,
            visibility_mode="STANDARD",
        )
    )
    auth_svc.evaluator.upsert_membership(
        WorkspaceMembershipEntity(
            id="mem-332b",
            workspace_id=WS_ID,
            user_id=default_user.id,
            role="TEAM_LEAD",
            access_mode="CONTRIBUTOR_ACTION_REQUIRED",
        )
    )
    wf = _make_workflow()

    class _WfStore:
        async def list_persisted_workflows(self) -> list[WorkflowDefinitionV2]:
            return [wf]

    class _DispatcherStub:
        async def dispatch(self, *_args: Any, **kwargs: Any) -> UnifiedProcessRunResult:
            return UnifiedProcessRunResult(
                run_id=kwargs["run_id"],
                workflow_id=wf.id,
                workflow_slug=wf.slug,
                workflow_version=wf.version,
                orchestration_type=wf.orchestration_type,
                execution_mode=wf.execution_mode,
                status="WAITING_FINAL_ANCHOR",
                inputs=kwargs["inputs"],
            )

    app.state.workflows_v2_sql_store = _WfStore()
    app.state.process_execution_dispatcher = _DispatcherStub()
    return app, TestClient(app), wf, str(default_user.id)


@pytest.mark.story("33.2b")
def test_workflow_run_endpoints_return_workspace_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run start, fetch, and HITL signal endpoints preserve `workspace_id`."""
    app, client, wf, user_id = _setup_scoped_workflow_client(monkeypatch)

    start_res = client.post(
        f"/api/v1/workflows/v2/{wf.id}/runs",
        json={"workspace_id": WS_ID, "inputs": {"objective": "Verify workspace_id"}},
    )
    assert start_res.status_code == 200
    started_run = start_res.json()["run"]
    run_id = started_run["run_id"]
    assert started_run["workspace_id"] == WS_ID

    get_warm = client.get(f"/api/v1/runs/{run_id}")
    assert get_warm.status_code == 200
    assert get_warm.json()["run"]["workspace_id"] == WS_ID

    # Simulate cold reload: clear RAM cache so PG18/SQL rehydration runs
    app.state.workflow_v2_runs_store.pop(run_id, None)
    ws_map = getattr(app.state.workflow_v2_runs_store, "workspaces", None)
    if isinstance(ws_map, dict):
        ws_map.pop(run_id, None)

    get_cold = client.get(f"/api/v1/runs/{run_id}")
    assert get_cold.status_code == 200
    assert get_cold.json()["run"]["workspace_id"] == WS_ID

    hitl_res = client.post(
        f"/api/v1/runs/{run_id}/hitl-signal",
        json={"action": "APPROVE", "actor_id": user_id},
    )
    assert hitl_res.status_code == 200
    assert hitl_res.json()["run"]["status"] == "COMPLETED_APPROVED"
    assert hitl_res.json()["run"]["workspace_id"] == WS_ID


@pytest.mark.story("33.2b")
@pytest.mark.asyncio
async def test_load_or_rehydrate_run_state_workspace_sync_fallbacks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Covers `ws_map` backfill, cached `workspace_id` sync, and cold SQL fallback."""

    class _RunsStoreWithWorkspaces(dict[str, BoundedWorkflowRunState]):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self.workspaces: dict[str, str | None] = {}

    sql_runs = SqlWorkflowV2RunsStore(session_maker=None)

    # 1. Warm RAM cache with `ws_map[run_id]` present while `cached.workspace_id` is None
    store_ws_map = _RunsStoreWithWorkspaces(
        {"run-ws-map": _make_run_state(run_id="run-ws-map", workspace_id=None)}
    )
    store_ws_map.workspaces["run-ws-map"] = WS_ID
    state_a, ws_a = await load_or_rehydrate_run_state(store_ws_map, sql_runs, "run-ws-map")
    assert state_a is not None
    assert ws_a == WS_ID
    assert state_a.workspace_id == WS_ID

    # 2. Warm RAM cache with `cached.workspace_id` set but absent from `ws_map`
    store_cached = _RunsStoreWithWorkspaces(
        {"run-ws-cached": _make_run_state(run_id="run-ws-cached", workspace_id=WS_ID)}
    )
    state_b, ws_b = await load_or_rehydrate_run_state(store_cached, sql_runs, "run-ws-cached")
    assert state_b is not None
    assert ws_b == WS_ID
    assert store_cached.workspaces["run-ws-cached"] == WS_ID

    # 3. Cold SQL rehydration where `raw["workspace_id"]` fills missing model `workspace_id`
    class _StubSqlRunsStore:
        async def get_run(self, run_id: str) -> dict[str, Any]:
            payload = _make_run_state(run_id=run_id, workspace_id=None).model_dump(mode="json")
            payload["workspace_id"] = WS_ID
            return payload

    monkeypatch.setattr(
        BoundedWorkflowRunState,
        "model_validate",
        classmethod(
            lambda _cls, raw: _make_run_state(run_id=str(raw["run_id"]), workspace_id=None)
        ),
    )
    cold_store = _RunsStoreWithWorkspaces()
    state_c, ws_c = await load_or_rehydrate_run_state(
        cold_store,
        _StubSqlRunsStore(),  # type: ignore[arg-type]
        "run-ws-cold",
    )
    assert state_c is not None
    assert ws_c == WS_ID
    assert state_c.workspace_id == WS_ID
    assert cold_store.workspaces["run-ws-cold"] == WS_ID


@pytest.mark.story("33.2b")
def test_pending_run_handlers_backfill_workspace_id_from_stored_scope(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GET run & HITL signal handlers backfill `workspace_id` from `stored_ws_id`."""
    _app, client, _wf, user_id = _setup_scoped_workflow_client(monkeypatch)
    run_id = "run-ws-backfill-handler"

    async def _fake_load_or_rehydrate(
        _runs_store: dict[str, BoundedWorkflowRunState],
        _sql_runs_store: SqlWorkflowV2RunsStore,
        target_run_id: str,
    ) -> tuple[BoundedWorkflowRunState, str]:
        return _make_run_state(run_id=target_run_id, workspace_id=None), WS_ID

    monkeypatch.setattr(
        _workflows_pending_runs,
        "load_or_rehydrate_run_state",
        _fake_load_or_rehydrate,
    )

    get_res = client.get(f"/api/v1/runs/{run_id}")
    assert get_res.status_code == 200
    assert get_res.json()["run"]["workspace_id"] == WS_ID

    hitl_res = client.post(
        f"/api/v1/runs/{run_id}/hitl-signal",
        json={"action": "APPROVE", "actor_id": user_id},
    )
    assert hitl_res.status_code == 200
    assert hitl_res.json()["run"]["status"] == "COMPLETED_APPROVED"
    assert hitl_res.json()["run"]["workspace_id"] == WS_ID
